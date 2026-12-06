"""Lock-free HTTP f32le PCM monitor audio stream service for browser Web Audio playback."""

import threading

import numpy as np

from src.audio import RingBufferMetrics, SpscRingBuffer
from src.dsp_core import DspBaseConstants


class AudioStreamConstants:
    """Buffer sizes, headers, and framing constants for in-browser audio monitoring."""

    MONITOR_RING_CAPACITY: int = 8192
    STREAM_CHUNK_FRAMES: int = 256
    CHANNEL_COUNT: int = 1
    SAMPLE_FORMAT: str = "f32le"
    CONTENT_TYPE_PCM: str = "application/octet-stream"
    HEADER_SAMPLE_RATE: str = "X-Audio-Sample-Rate"
    HEADER_CHANNELS: str = "X-Audio-Channels"
    HEADER_FORMAT: str = "X-Audio-Format"
    ROUTE_MONITOR_STREAM: str = "/api/audio/monitor/stream"
    IDLE_POLL_SECONDS: float = 0.002
    BYTES_PER_FLOAT32: int = 4
    CHUNK_TERMINATOR: bytes = b"0\r\n\r\n"


class BrowserAudioStreamService:
    """Feeds monitor audio from the DSP worker to the browser page over chunked f32le HTTP."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        ring_capacity: int = AudioStreamConstants.MONITOR_RING_CAPACITY,
        chunk_frames: int = AudioStreamConstants.STREAM_CHUNK_FRAMES,
    ) -> None:
        self.m_sample_rate: int = sample_rate
        self._chunk_frames: int = max(64, chunk_frames)
        self._pcm_ring: SpscRingBuffer = SpscRingBuffer(capacity=ring_capacity)
        self._read_scratch: np.ndarray = np.zeros(self._chunk_frames, dtype=np.float32)
        self._silence_bytes: bytes = np.zeros(self._chunk_frames, dtype="<f4").tobytes()
        self._is_muted_for_recording: bool = False
        self._active_clients: int = 0
        self._session_generation: int = 0
        self._client_lock: threading.Lock = threading.Lock()

    def get_sample_rate(self) -> int:
        """Return configured stream sample rate in Hz."""
        return self.m_sample_rate

    def set_sample_rate(self, sample_rate: int) -> bool:
        """Update advertised sample rate and flush ring buffer."""
        self.m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
        self._pcm_ring.m_reset()
        return True

    def get_chunk_frames(self) -> int:
        """Return default frame count per HTTP PCM chunk."""
        return self._chunk_frames

    def set_recording_mute(self, muted: bool) -> bool:
        """Suppress live monitor playback while A/B recording is active."""
        self._is_muted_for_recording = muted
        if muted:
            self._pcm_ring.m_reset()
        return True

    def is_muted_for_recording(self) -> bool:
        """Return True when live browser monitor playback is muted for recording."""
        return self._is_muted_for_recording

    def begin_session(self) -> int:
        """Start a new single-consumer HTTP stream session, superseding any stale listener."""
        with self._client_lock:
            self._session_generation += 1
            self._active_clients += 1
            self._pcm_ring.m_reset()
            return self._session_generation

    def is_session_current(self, session_id: int) -> bool:
        """Return True if session_id is still the active monitor listener."""
        with self._client_lock:
            return session_id == self._session_generation

    def invalidate_sessions(self) -> int:
        """Invalidate any active HTTP stream listeners so idle threads terminate promptly."""
        with self._client_lock:
            self._session_generation += 1
            return self._session_generation

    def register_client(self) -> int:
        """Track a newly connected browser Web Audio listener and return active count."""
        with self._client_lock:
            self._active_clients += 1
            if self._active_clients == 1:
                self._pcm_ring.m_reset()
            return self._active_clients

    def unregister_client(self) -> int:
        """Decrement active listener count on disconnect and return remaining count."""
        with self._client_lock:
            self._active_clients = max(0, self._active_clients - 1)
            return self._active_clients

    def get_active_clients(self) -> int:
        """Return count of currently connected browser monitor stream clients."""
        with self._client_lock:
            return self._active_clients

    def push_monitor_block(self, samples: np.ndarray) -> int:
        """Lock-free push from DSP worker into the browser monitor ring buffer."""
        if self._is_muted_for_recording or samples.size == 0:
            return 0
        # Only queue when at least one listener or testing consumer is active/reading
        return self._pcm_ring.m_write(samples)

    def has_chunk_ready(self, frame_count: int | None = None) -> bool:
        """Return True when at least frame_count samples are queued (or recording mute is active).
        """
        target = self._chunk_frames if frame_count is None else max(1, frame_count)
        return self._is_muted_for_recording or self._pcm_ring.m_available_read() >= target

    def read_pcm_chunk(self, frame_count: int | None = None) -> bytes:
        """Pop frame_count little-endian float32 PCM bytes (returns silence while muted for
        recording).
        """
        target = self._chunk_frames if frame_count is None else max(1, frame_count)
        if self._is_muted_for_recording:
            if target == self._chunk_frames:
                return self._silence_bytes
            return np.zeros(target, dtype="<f4").tobytes()

        if target == self._chunk_frames:
            buf = self._read_scratch
        else:
            buf = np.zeros(target, dtype=np.float32)

        self._pcm_ring.m_read_into(buf)
        return buf.astype("<f4", copy=False).tobytes()

    def get_stream_headers(self) -> dict[str, str]:
        """Return HTTP headers describing the live f32le PCM audio stream."""
        return {
            AudioStreamConstants.HEADER_SAMPLE_RATE: str(self.m_sample_rate),
            AudioStreamConstants.HEADER_CHANNELS: str(AudioStreamConstants.CHANNEL_COUNT),
            AudioStreamConstants.HEADER_FORMAT: AudioStreamConstants.SAMPLE_FORMAT,
        }

    def get_ring_metrics(self) -> RingBufferMetrics:
        """Return ring buffer diagnostics for telemetry monitoring."""
        return self._pcm_ring.m_get_metrics()

    def flush_ring(self) -> bool:
        """Clear queued PCM samples without terminating active HTTP listener sessions."""
        return self._pcm_ring.m_reset()

    def reset(self) -> bool:
        """Invalidate active stream listeners, flush buffered samples, and clear mute state."""
        self.invalidate_sessions()
        self._is_muted_for_recording = False
        return self._pcm_ring.m_reset()


__all__ = [
    "AudioStreamConstants",
    "BrowserAudioStreamService",
]
