"""Drift-corrected server-side output stream feeding one playback device (Task 21-002A)."""

import threading
from typing import Any

import numpy as np

from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.master_output_constants import MasterOutputConstants
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math import (
    DspConstants,
    FillLevelDriftController,
    SpscRingBuffer,
    VariableRateResampler,
)


class HardwareOutputStreamService:
    """Streams mono DSP blocks into a device on its own clock via producer-side ASRC.

    The DSP worker calls m_push_block: a PI loop on the ring fill picks the resampling ratio, the
    resampler renders the block at that ratio and the result is written into an SPSC ring. The
    PortAudio callback only copies from the ring into every output channel (mono duplicated) and
    never allocates or blocks.
    """

    def __init__(self, stream_factory: IAudioStreamFactory) -> None:
        """Bind the stream factory and pre-allocate ring, resampler and scratch buffers."""
        try:
            self.__m_factory: IAudioStreamFactory = stream_factory
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_stream: IManagedAudioStream | None = None
            self.__m_ring: SpscRingBuffer = SpscRingBuffer(MasterOutputConstants.RING_CAPACITY)
            self.__m_resampler: VariableRateResampler = VariableRateResampler()
            self.__m_ctrl: FillLevelDriftController = FillLevelDriftController()
            self.__m_cb_scratch: np.ndarray = np.zeros(
                MasterOutputConstants.CALLBACK_SCRATCH_FRAMES, dtype=np.float32
            )
            self.__m_out_scratch: np.ndarray = np.zeros(
                DspBaseConstants.DEFAULT_BUFFER_SIZE * 2 + MasterOutputConstants.OUT_SCRATCH_MARGIN,
                dtype=np.float32,
            )
            self.__m_active: bool = False
            self.__m_primed: bool = False
            self.__m_target: int = 1
            self.__m_out_acc: float = DspConstants.ZERO
            self.__m_device_name: str = ""
            self.__m_device_index: int = -1
            self.__m_state: str = MasterOutputConstants.STATE_NONE
            self.__m_message: str = ""
        except Exception as exc:
            raise RuntimeError(f"Failed initializing HardwareOutputStreamService: {exc}") from exc
        finally:
            pass

    def m_open(
        self, device_index: int, device_name: str, sample_rate: int, block_size: int
    ) -> ServiceResult[bool]:
        """(Re)open the stream on device_index at the engine rate; closes any previous stream."""
        try:
            with self.__m_lock:
                self.__m_close_locked()
                self.__m_device_name = device_name
                self.__m_device_index = device_index
                self.__m_target = max(
                    block_size,
                    int(
                        sample_rate * MasterOutputConstants.TARGET_FILL_MS / DspConstants.MS_PER_SEC
                    ),
                )
                self.__m_ctrl.m_configure(sample_rate, float(self.__m_target))
                self.__m_resampler.m_configure(sample_rate, sample_rate)
                need = block_size * 2 + MasterOutputConstants.OUT_SCRATCH_MARGIN
                if self.__m_out_scratch.shape[0] < need:
                    self.__m_out_scratch = np.zeros(need, dtype=np.float32)
                self.__m_ring.m_reset()
                self.__m_out_acc = DspConstants.ZERO
                self.__m_primed = False
                res = self.__m_factory.m_open_output_stream(
                    device_index,
                    sample_rate,
                    block_size,
                    MasterOutputConstants.OUTPUT_CHANNELS,
                    self.m_audio_callback,
                )
                stream = res.m_get_data()
                if res.m_is_err() or stream is None:
                    return self.__m_fail_locked(res.m_get_message())
                if not stream.m_start():
                    stream.m_close()
                    return self.__m_fail_locked("Output stream failed to start")
                self.__m_stream = stream
                self.__m_active = True
                self.__m_state = MasterOutputConstants.STATE_STREAMING
                self.__m_message = MasterOutputConstants.MSG_OPENED
                return ServiceResult.s_Ok(True, MasterOutputConstants.MSG_OPENED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed opening output: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def __m_fail_locked(self, message: str) -> ServiceResult[bool]:
        """Record an error state (lock held) and return the failure result."""
        try:
            self.__m_active = False
            self.__m_state = MasterOutputConstants.STATE_ERROR
            self.__m_message = message
            return ServiceResult.s_Err(self.__m_message, StatusCode.ERROR, False)
        except Exception:
            return ServiceResult.s_Err("Output stream error", StatusCode.ERROR, False)
        finally:
            pass

    def __m_close_locked(self) -> bool:
        """Stop and close the current stream (lock held)."""
        try:
            self.__m_active = False
            stream = self.__m_stream
            self.__m_stream = None
            if stream is not None:
                stream.m_stop()
                stream.m_close()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Close the stream and return to the None state."""
        try:
            with self.__m_lock:
                self.__m_close_locked()
                self.__m_device_name = ""
                self.__m_device_index = -1
                self.__m_state = MasterOutputConstants.STATE_NONE
                self.__m_message = MasterOutputConstants.MSG_CLOSED
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_missing(self, device_name: str) -> bool:
        """Close any stream and report that the saved device is not present."""
        try:
            with self.__m_lock:
                self.__m_close_locked()
                self.__m_device_name = device_name
                self.__m_device_index = -1
                self.__m_state = MasterOutputConstants.STATE_MISSING
                self.__m_message = f"Device '{device_name}' not found"
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return True while a stream is open and accepting blocks."""
        try:
            return self.__m_active
        except Exception:
            return False
        finally:
            pass

    def m_push_block(self, block: np.ndarray) -> int:
        """DSP worker: resample block by the PI ratio and queue it; returns samples queued."""
        locked = False
        try:
            if not self.__m_active or block is None:
                return 0
            locked = self.__m_lock.acquire(blocking=False)
            if not locked or not self.__m_active:
                return 0
            n = int(block.shape[0])
            if n <= 0:
                return 0
            ratio = self.__m_ctrl.m_update(self.__m_ring.m_available_read(), n)
            self.__m_out_acc += float(n) / ratio
            out_n = min(int(self.__m_out_acc), int(self.__m_out_scratch.shape[0]))
            self.__m_out_acc -= float(out_n)
            if out_n <= 0:
                return 0
            done = self.__m_resampler.m_synthesize_into(block, self.__m_out_scratch, out_n, ratio)
            return self.__m_ring.m_write(self.__m_out_scratch[:done])
        except Exception:
            return 0
        finally:
            if locked:
                self.__m_lock.release()

    def m_audio_callback(
        self, outdata: np.ndarray, frames: int, time_info: object, status: object
    ) -> bool:
        """PortAudio callback: copy queued mono into every channel; silence until primed.

        Returns True when queued audio was played (sounddevice ignores the value).
        """
        try:
            _ = (time_info, status)
            n = frames
            ring = self.__m_ring
            if n > self.__m_cb_scratch.shape[0]:
                outdata.fill(DspConstants.ZERO)
                return False
            if not self.__m_primed:
                if ring.m_available_read() < self.__m_target:
                    outdata.fill(DspConstants.ZERO)
                    return False
                self.__m_primed = True
            mono = self.__m_cb_scratch[:n]
            short = ring.m_available_read() < n
            ring.m_read_into(mono)
            for ch in range(int(outdata.shape[1])):
                outdata[:n, ch] = mono
            if short:
                self.__m_primed = False
            return True
        except Exception:
            outdata.fill(DspConstants.ZERO)
            return False
        finally:
            pass

    def m_get_status_dict(self) -> dict[str, Any]:
        """Return device, state, drift, fill and xrun counters for the API."""
        try:
            k = MasterOutputConstants
            return {
                k.KEY_DEVICE: self.__m_device_name,
                k.KEY_DEVICE_INDEX: self.__m_device_index,
                k.KEY_STATE: self.__m_state,
                k.KEY_MESSAGE: self.__m_message,
                k.KEY_DRIFT_PPM: round(self.__m_ctrl.m_get_drift_ppm(), 2),
                k.KEY_FILL_MS: round(self.__m_ctrl.m_get_fill_ms(), 2),
                k.KEY_UNDERRUNS: self.__m_ring.m_get_underrun_count(),
                k.KEY_OVERRUNS: self.__m_ring.m_get_overrun_count(),
            }
        except Exception:
            return {MasterOutputConstants.KEY_STATE: MasterOutputConstants.STATE_ERROR}
        finally:
            pass
