"""Lock-free HTTP f32le PCM monitor audio stream service for browser Web Audio playback.

The SPSC ring has one producer (DSP worker) and one consumer (the current HTTP stream
thread). Flushes requested from other threads only raise a flag; the consumer applies
it by advancing its read cursor to the producer's write cursor as it was at the
request, so the write cursor is never touched and newer samples are kept. Ring
overrun/underrun counts are reported relative to the last applied flush.
"""

import threading

import numpy as np

from src.api.audio_stream_constants import AudioStreamConstants
from src.audio import RingBufferMetrics, SpscRingBuffer
from src.dsp_core import DspBaseConstants


class BrowserAudioStreamService:
    """Feeds monitor audio from the DSP worker to the browser page over chunked f32le HTTP."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        ring_capacity: int = AudioStreamConstants.MONITOR_RING_CAPACITY,
        chunk_frames: int = AudioStreamConstants.STREAM_CHUNK_FRAMES,
    ) -> None:
        """Initialize monitor ring buffer, scratch array, and client synchronization."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_chunk_frames: int = max(AudioStreamConstants.MIN_CHUNK_FRAMES, chunk_frames)
            self.__m_pcm_ring: SpscRingBuffer = SpscRingBuffer(capacity=ring_capacity)
            self.__m_read_scratch: np.ndarray = np.zeros(self.__m_chunk_frames, dtype=np.float32)
            self.__m_silence_bytes: bytes = np.zeros(self.__m_chunk_frames, dtype="<f4").tobytes()
            self.__m_is_muted_for_recording: bool = False
            self.__m_flush_requested: bool = False
            self.__m_flush_mark: int = 0  # ring write cursor at the latest flush request
            self.__m_overrun_base: int = 0  # counter values at the last applied flush
            self.__m_underrun_base: int = 0
            self.__m_active_clients: int = 0
            self.__m_session_generation: int = 0
            self.__m_client_lock: threading.Lock = threading.Lock()
        except Exception:
            raise
        finally:
            pass

    def m_get_sample_rate(self) -> int:
        """Return configured stream sample rate in Hz."""
        try:
            return self.m_sample_rate
        except Exception:
            return DspBaseConstants.DEFAULT_SAMPLE_RATE
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> bool:
        """Update advertised sample rate and request a consumer-side flush of queued samples."""
        try:
            self.m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.__m_request_flush()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_chunk_frames(self) -> int:
        """Return default frame count per HTTP PCM chunk."""
        try:
            return self.__m_chunk_frames
        except Exception:
            return AudioStreamConstants.STREAM_CHUNK_FRAMES
        finally:
            pass

    def m_set_recording_mute(self, muted: bool) -> bool:
        """Suppress live monitor playback while A/B recording is active."""
        try:
            self.__m_is_muted_for_recording = muted
            if muted:
                self.__m_request_flush()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_muted_for_recording(self) -> bool:
        """Return True when live browser monitor playback is muted for recording."""
        try:
            return self.__m_is_muted_for_recording
        except Exception:
            return False
        finally:
            pass

    def m_begin_session(self) -> int:
        """Start a new single-consumer HTTP stream session, superseding any stale listener."""
        try:
            with self.__m_client_lock:
                self.__m_session_generation += 1
                self.__m_active_clients += 1
                self.__m_request_flush()
                return self.__m_session_generation
        except Exception:
            return 0
        finally:
            pass

    def m_is_session_current(self, session_id: int) -> bool:
        """Return True if session_id is still the active monitor listener."""
        try:
            with self.__m_client_lock:
                return session_id == self.__m_session_generation
        except Exception:
            return False
        finally:
            pass

    def m_invalidate_sessions(self) -> int:
        """Invalidate any active HTTP stream listeners so idle threads terminate promptly."""
        try:
            with self.__m_client_lock:
                self.__m_session_generation += 1
                return self.__m_session_generation
        except Exception:
            return 0
        finally:
            pass

    def m_register_client(self) -> int:
        """Track a newly connected browser Web Audio listener and return active count."""
        try:
            with self.__m_client_lock:
                self.__m_active_clients += 1
                if self.__m_active_clients == 1:
                    self.__m_request_flush()
                return self.__m_active_clients
        except Exception:
            return 0
        finally:
            pass

    def m_unregister_client(self) -> int:
        """Decrement active listener count on disconnect and return remaining count."""
        try:
            with self.__m_client_lock:
                self.__m_active_clients = max(0, self.__m_active_clients - 1)
                return self.__m_active_clients
        except Exception:
            return 0
        finally:
            pass

    def m_get_active_clients(self) -> int:
        """Return count of currently connected browser monitor stream clients."""
        try:
            with self.__m_client_lock:
                return self.__m_active_clients
        except Exception:
            return 0
        finally:
            pass

    def m_push_monitor_block(self, samples: np.ndarray) -> int:
        """Lock-free push from DSP worker into the browser monitor ring buffer."""
        try:
            if self.__m_is_muted_for_recording or samples.size == 0:
                return 0
            return self.__m_pcm_ring.m_write(samples)
        except Exception:
            return 0
        finally:
            pass

    def m_drop_stale_and_check_chunk(self, frame_count: int | None = None) -> bool:
        """Apply a pending flush, then say whether a chunk is queued or recording mute is on."""
        try:
            target = self.__m_chunk_frames if frame_count is None else max(1, frame_count)
            with self.__m_client_lock:  # HTTP threads only; the DSP producer never takes it
                self.__m_apply_pending_flush()
            return (
                self.__m_is_muted_for_recording
                or self.__m_pcm_ring.m_available_read() >= target
            )
        except Exception:
            return False
        finally:
            pass

    def __m_request_flush(self) -> bool:
        """Any thread: mark every sample written so far as stale for the consumer to skip."""
        try:
            self.__m_flush_mark = self.__m_pcm_ring.m_get_write_position()
            self.__m_flush_requested = True
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_apply_pending_flush(self) -> bool:
        """Consumer side: skip samples written before the flush request (read cursor only)."""
        try:
            if not self.__m_flush_requested:
                return False
            self.__m_flush_requested = False
            self.__m_pcm_ring.m_skip_to(self.__m_flush_mark)
            self.__m_overrun_base = self.__m_pcm_ring.m_get_overrun_count()
            self.__m_underrun_base = self.__m_pcm_ring.m_get_underrun_count()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_read_pcm_chunk(
        self, frame_count: int | None = None, session_id: int | None = None
    ) -> bytes:
        """Pop frame_count f32le PCM bytes (silence while muted for recording).

        With session_id, a superseded session reads nothing, so an old stream
        thread never consumes samples meant for the new session.
        """
        try:
            target = self.__m_chunk_frames if frame_count is None else max(1, frame_count)
            with self.__m_client_lock:  # HTTP threads only; the DSP producer never takes it
                if session_id is not None and session_id != self.__m_session_generation:
                    return b""
                return self.__m_read_pcm_bytes(target)
        except Exception:
            return self.__m_silence_bytes
        finally:
            pass

    def __m_read_pcm_bytes(self, target: int) -> bytes:
        """Consumer read of target samples as f32le bytes, applying any pending flush first."""
        try:
            self.__m_apply_pending_flush()
            if self.__m_is_muted_for_recording:
                if target == self.__m_chunk_frames:
                    return self.__m_silence_bytes
                return np.zeros(target, dtype="<f4").tobytes()

            if target == self.__m_chunk_frames:
                buf = self.__m_read_scratch
            else:
                buf = np.zeros(target, dtype=np.float32)

            self.__m_pcm_ring.m_read_into(buf)
            return buf.astype("<f4", copy=False).tobytes()
        except Exception:
            return self.__m_silence_bytes
        finally:
            pass

    def m_get_stream_headers(self) -> dict[str, str]:
        """Return HTTP headers describing the live f32le PCM audio stream."""
        try:
            return {
                AudioStreamConstants.HEADER_SAMPLE_RATE: str(self.m_sample_rate),
                AudioStreamConstants.HEADER_CHANNELS: str(AudioStreamConstants.CHANNEL_COUNT),
                AudioStreamConstants.HEADER_FORMAT: AudioStreamConstants.SAMPLE_FORMAT,
            }
        except Exception:
            return {}
        finally:
            pass

    def m_get_ring_metrics(self) -> RingBufferMetrics:
        """Return ring diagnostics; overrun/underrun counts start at the last applied flush."""
        try:
            raw = self.__m_pcm_ring.m_get_metrics()
            return RingBufferMetrics(
                capacity=raw.m_get_capacity(),
                unread_samples=raw.m_get_unread_samples(),
                overrun_count=max(0, raw.m_get_overrun_count() - self.__m_overrun_base),
                underrun_count=max(0, raw.m_get_underrun_count() - self.__m_underrun_base),
            )
        except Exception:
            return self.__m_pcm_ring.m_get_metrics()
        finally:
            pass

    def m_flush_ring(self) -> bool:
        """Request a consumer-side flush of queued PCM samples; listener sessions stay active."""
        try:
            return self.__m_request_flush()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Invalidate stream listeners, request a consumer-side flush, and clear mute state."""
        try:
            self.m_invalidate_sessions()
            self.__m_is_muted_for_recording = False
            self.__m_request_flush()
            return True
        except Exception:
            return False
        finally:
            pass
