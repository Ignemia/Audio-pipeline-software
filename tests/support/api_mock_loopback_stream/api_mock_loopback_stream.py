"""Minimal silent loopback stream for isolated API server integration tests."""

import time

import numpy as np

from src.audio import ILoopbackStream, LoopbackPacket


class ApiMockLoopbackStream(ILoopbackStream):
    """Minimal silent loopback stream for isolated API server integration tests."""

    def m_start(self) -> bool:
        """Start mock loopback capture."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop mock loopback capture."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Release mock loopback stream."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_native_sample_rate(self) -> int:
        """Return nominal 48 kHz sample rate."""
        try:
            return 48000
        except Exception:
            raise
        finally:
            pass

    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Return empty packet to avoid blocking worker loop."""
        try:
            _ = max_frames
            return LoopbackPacket(np.zeros(0, dtype=np.float32), arrival_s=time.perf_counter())
        except Exception:
            raise
        finally:
            pass
