"""Abstract speaker loopback capture handle allowing deterministic mock injection."""

from abc import ABC, abstractmethod

from src.audio.loopback_packet import LoopbackPacket


class ILoopbackStream(ABC):
    """Abstract speaker loopback capture handle allowing deterministic mocking."""

    @abstractmethod
    def m_start(self) -> bool:
        """Start loopback packet capture."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_stop(self) -> bool:
        """Stop loopback packet capture."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_close(self) -> bool:
        """Release underlying COM or native loopback handles."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_get_native_sample_rate(self) -> int:
        """Return captured speaker stream sample rate in Hz."""
        try:
            return 0
        except Exception:
            return 0
        finally:
            pass

    @abstractmethod
    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Return the next queued packet as mono float32 without blocking."""
        try:
            _ = max_frames
            return LoopbackPacket.s_Empty()
        except Exception:
            return LoopbackPacket.s_Empty(is_error=True)
        finally:
            pass

    def m_keep_speakers_awake(self) -> bool:
        """Write silence to the speakers; False for a stream that needs none."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_wait_for_packet(self, timeout_ms: int) -> bool:
        """Wait up to timeout_ms for next event-driven packet (False for polling streams)."""
        try:
            _ = timeout_ms
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_get_device_period_frames(self) -> int:
        """Return how many source frames the speaker delivers at a time."""
        try:
            return 0
        except Exception:
            return 0
        finally:
            pass

    def m_is_event_driven(self) -> bool:
        """Return True when packet arrival uses OS event signaling."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_is_silent_keeper_active(self) -> bool:
        """Return True when companion silent render stream keeps endpoint ticks active."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

