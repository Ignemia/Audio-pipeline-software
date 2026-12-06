"""Minimal silent loopback stream for isolated API server integration tests."""

import numpy as np

from src.audio import ILoopbackStream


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

    def m_read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        """Return empty packet to avoid blocking worker loop."""
        try:
            _ = max_frames
            return (np.zeros(0, dtype=np.float32), True)
        except Exception:
            raise
        finally:
            pass
