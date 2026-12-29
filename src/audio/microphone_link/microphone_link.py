"""The open microphone and the ring that carries its sound to the DSP worker."""

import contextlib
import math
import time
from collections.abc import Callable

import numpy as np

from src.audio.audio_engine_config import AudioEngineConfig
from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import DspBaseConstants, ServiceResult, TimeUnitConstants
from src.dsp_math import (
    AudioFormatAdapter,
    DspUnitConverter,
    RingBufferConstants,
    RingBufferMetrics,
    SampleSanitizer,
    SpscRingBuffer,
    StepDeclicker,
)


class MicrophoneLink:
    """Opens and closes the microphone; its callback writes the ring, the DSP worker reads it.

    The engine opens, closes and prepares it under its lifecycle lock.

    Sound is lost when a callback comes later than the buffer of the device lasts, and when the
    ring is full. Both are counted. Where the ring was full, the sound after the gap is joined to
    the sound before it; PortAudio hides where the device left something out.
    """

    def __init__(
        self,
        stream_factory: IAudioStreamFactory,
        block_size: int,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        """Bind the stream factory and make a ring for the block size.

        clock (seconds, monotonic) times the callbacks; tests inject a virtual one.
        """
        try:
            self.__m_clock: Callable[[], float] = clock
            self.__m_stream_factory: IAudioStreamFactory = stream_factory
            self.__m_stream: IManagedAudioStream | None = None
            self.__m_ring: SpscRingBuffer = MicrophoneLink.c_EnsureRing(
                None, block_size, DspBaseConstants.DEFAULT_SAMPLE_RATE
            )
            self.__m_mono: np.ndarray = np.zeros(block_size, dtype=np.float32)
            # from here on written by the microphone callback only, while it runs
            self.__m_losses: int = 0
            self.__m_buffer_s: float = 0.0  # what the device keeps for a late callback; 0: unknown
            self.__m_called_at: float = 0.0  # 0: not called since the start
            self.__m_last_sample: float = 0.0
            self.__m_join: StepDeclicker = StepDeclicker()
            self.__m_join_frames: int = 0
            self.__m_join_left: int = 0  # samples until the join has faded
            self.__m_prepare_join(block_size, DspBaseConstants.DEFAULT_SAMPLE_RATE)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing MicrophoneLink: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_EnsureRing(
        ring: SpscRingBuffer | None, block_size: int, sample_rate: int
    ) -> SpscRingBuffer:
        """Return a ring for at least 4 engine blocks and for all that a late callback brings."""
        try:
            blocks = block_size * RingBufferConstants.BLOCK_MULTIPLIER
            reserve = DspUnitConverter.s_MsToSamples(
                AudioEngineConstants.CAPTURE_RESERVE_MS, sample_rate
            )
            # one block waits already, one is in the buffer of the device beside the reserve
            late = 2 * block_size + reserve
            return SpscRingBuffer.s_Ensure(
                ring, max(RingBufferConstants.DEFAULT_CAPACITY, blocks, late)
            )
        except Exception:
            return SpscRingBuffer(capacity=RingBufferConstants.DEFAULT_CAPACITY)
        finally:
            pass

    def __m_prepare_join(self, block_size: int, sample_rate: int) -> bool:
        """Take the memory for joins in blocks of this size, and forget the sound before."""
        try:
            self.__m_join_frames = DspUnitConverter.s_MsToSamples(
                AudioEngineConstants.CAPTURE_JOIN_MS, sample_rate
            )
            self.__m_join_left = 0
            self.__m_last_sample = 0.0
            self.__m_join.m_configure(self.__m_join_frames)
            return self.__m_join.m_ensure(block_size)
        except Exception as exc:
            raise RuntimeError(f"Microphone joins could not be prepared: {exc}") from exc
        finally:
            pass

    def m_prepare(self, block_size: int, sample_rate: int) -> bool:
        """Give an empty ring for block size and microphone rate; only while it is closed."""
        try:
            self.__m_ring = MicrophoneLink.c_EnsureRing(self.__m_ring, block_size, sample_rate)
            self.__m_mono = np.zeros(block_size, dtype=np.float32)
            self.__m_prepare_join(block_size, sample_rate)
            return self.__m_ring.m_reset()
        except Exception as exc:
            raise RuntimeError(f"Microphone buffer could not be prepared: {exc}") from exc
        finally:
            pass

    def m_open(self, config: AudioEngineConfig) -> ServiceResult[bool]:
        """Open the microphone of config; its callbacks begin with m_start."""
        try:
            opened = self.__m_stream_factory.m_open_input_stream(
                device_index=config.m_input_device_index,
                sample_rate=config.m_input_sample_rate,
                block_size=config.m_get_buffer_size_samples(),
                callback=self.__m_on_input_callback,
            )
            stream = opened.m_get_data()
            if opened.m_is_err() or stream is None:
                return opened.m_as_error(False)
            self.__m_stream = stream
            return ServiceResult.s_Ok(True, opened.m_get_message())
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Begin the callbacks of the open microphone."""
        try:
            stream = self.__m_stream
            if stream is None:
                return False
            self.__m_buffer_s = stream.m_get_capture_buffer_ms() / TimeUnitConstants.MS_PER_SEC
            self.__m_called_at = 0.0
            return stream.m_start()
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Stop and close the microphone; one that stays open can block its next start: logged."""
        try:
            stream = self.__m_stream
            if stream is None:
                return True
            is_stopped = False
            with contextlib.suppress(Exception):
                is_stopped = stream.m_stop()
            is_closed = stream.m_close() and is_stopped
            if not is_closed:
                RuntimeLog.s_Warning(
                    AudioEngineConstants.MSG_INPUT_NOT_CLOSED, RuntimeEventCategory.DEVICE
                )
            return is_closed
        except Exception:
            return False
        finally:
            self.__m_stream = None

    def m_get_latency_ms(self) -> float:
        """Return the delay the open microphone reports; 0.0 without one."""
        try:
            stream = self.__m_stream
            return stream.m_get_latency_ms() if stream is not None else 0.0
        except Exception as exc:
            raise RuntimeError(f"Microphone delay unavailable: {exc}") from exc
        finally:
            pass

    def __m_on_input_callback(
        self, indata: np.ndarray, _frames: int, _time_info: object, status: object
    ) -> bool:
        """Hard real-time audio callback: puts the sound, as mono, into the ring.

        It neither locks nor allocates; the DSP worker cleans the samples. A driver that picks
        its own block size may give more than one engine block at once.
        """
        try:
            # sound lost before it came here; PortAudio says so on some systems, never for WASAPI
            if self.__m_is_too_late() or getattr(status, "input_overflow", False):
                self.__m_losses += 1
            if indata.shape[1] == 1 and self.__m_join_left <= 0:
                self.__m_store(indata[:, 0])
                return True
            block_size = self.__m_mono.shape[0]
            for start in range(0, indata.shape[0], block_size):
                part = indata[start : start + block_size]
                frames = AudioFormatAdapter.s_DownmixInto(part, self.__m_mono)
                self.__m_store(self.__m_mono[:frames])
            return True
        except Exception:
            self.__m_losses += 1  # shown in the health report: this thread writes no log
            self.__m_begin_join()
            return True
        finally:
            pass

    def __m_is_too_late(self) -> bool:
        """Return True when the device had to drop sound since the callback before this one."""
        try:
            before, now = self.__m_called_at, self.__m_clock()
            self.__m_called_at = now
            return before > 0.0 and 0.0 < self.__m_buffer_s < now - before
        except Exception:
            return False
        finally:
            pass

    def __m_store(self, sound: np.ndarray) -> bool:
        """Put mono sound into the ring; False when some of it was lost because the ring is full.

        While a join fades, sound is the scratch array, which it may change.
        """
        try:
            frames = int(sound.shape[0])
            if frames == 0:
                return True
            if self.__m_join_left > 0 and self.__m_ring.m_available_write() > 0:
                self.__m_join.m_apply(sound, 0, frames)
                self.__m_join_left -= frames
            written = self.__m_ring.m_write(sound)
            if written > 0:
                self.__m_last_sample = float(sound[written - 1])
            if written < frames:
                self.__m_begin_join()
            return written == frames
        except Exception:
            raise  # the callback counts it
        finally:
            pass

    def __m_begin_join(self) -> bool:
        """Sound was left out: let the next sound start at the last sample that was kept."""
        try:
            last = self.__m_last_sample  # not cleaned yet: the DSP worker does that
            self.__m_join.m_hold(last if math.isfinite(last) else 0.0)
            self.__m_join_left = self.__m_join_frames
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_available(self) -> int:
        """DSP worker: return how many samples wait in the ring."""
        try:
            return self.__m_ring.m_available_read()
        except Exception:
            return 0
        finally:
            pass

    def m_read_into(self, block: np.ndarray) -> int:
        """DSP worker: move the next samples into block, cleaned; returns how many were there."""
        try:
            count = self.__m_ring.m_read_into(block)
            SampleSanitizer.s_SanitizeInPlace(block)
            return count
        except Exception as exc:
            raise RuntimeError(f"Microphone buffer could not be read: {exc}") from exc
        finally:
            pass

    def m_get_ring_metrics(self) -> RingBufferMetrics:
        """Return the counters of the ring."""
        try:
            return self.__m_ring.m_get_metrics()
        except Exception as exc:
            raise RuntimeError(f"Microphone buffer counters unavailable: {exc}") from exc
        finally:
            pass

    def m_get_loss_metrics(self) -> RingBufferMetrics:
        """Return how often sound was lost before the ring, as overruns.

        The callback failed, or it came later than the buffer of the device lasts.
        """
        try:
            return RingBufferMetrics(0, 0, overrun_count=self.__m_losses, underrun_count=0)
        except Exception as exc:
            raise RuntimeError(f"Microphone losses unavailable: {exc}") from exc
        finally:
            pass
