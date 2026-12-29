"""The open microphone and the ring that carries its sound to the DSP worker."""

import contextlib

import numpy as np

from src.audio.audio_engine_config import AudioEngineConfig
from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import DspBaseConstants, ServiceResult
from src.dsp_math import (
    AudioFormatAdapter,
    DspUnitConverter,
    RingBufferConstants,
    RingBufferMetrics,
    SampleSanitizer,
    SpscRingBuffer,
)


class MicrophoneLink:
    """Opens and closes the microphone; its callback writes the ring, the DSP worker reads it.

    The engine opens, closes and prepares it under its lifecycle lock.
    """

    def __init__(self, stream_factory: IAudioStreamFactory, block_size: int) -> None:
        """Bind the stream factory and make a ring for the block size."""
        try:
            self.__m_stream_factory: IAudioStreamFactory = stream_factory
            self.__m_stream: IManagedAudioStream | None = None
            self.__m_ring: SpscRingBuffer = MicrophoneLink.c_EnsureRing(
                None, block_size, DspBaseConstants.DEFAULT_SAMPLE_RATE
            )
            self.__m_mono: np.ndarray = np.zeros(block_size, dtype=np.float32)
            self.__m_losses: int = 0  # written by the microphone callback only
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

    def m_prepare(self, block_size: int, sample_rate: int) -> bool:
        """Give an empty ring for block size and microphone rate; only while it is closed."""
        try:
            self.__m_ring = MicrophoneLink.c_EnsureRing(self.__m_ring, block_size, sample_rate)
            self.__m_mono = np.zeros(block_size, dtype=np.float32)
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
            return self.__m_stream is not None and self.__m_stream.m_start()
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
            if getattr(status, "input_overflow", False):  # sound lost before it came here
                self.__m_losses += 1
            if indata.shape[1] == 1:
                self.__m_ring.m_write(indata[:, 0])
                return True
            block_size = self.__m_mono.shape[0]
            for start in range(0, indata.shape[0], block_size):
                part = indata[start : start + block_size]
                frames = AudioFormatAdapter.s_DownmixInto(part, self.__m_mono)
                self.__m_ring.m_write(self.__m_mono[:frames])
            return True
        except Exception:
            self.__m_losses += 1  # shown in the health report: this thread writes no log
            return True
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
        """Return the blocks lost before the ring, by Windows or a failed callback, as overruns."""
        try:
            return RingBufferMetrics(0, 0, overrun_count=self.__m_losses, underrun_count=0)
        except Exception as exc:
            raise RuntimeError(f"Microphone losses unavailable: {exc}") from exc
        finally:
            pass
