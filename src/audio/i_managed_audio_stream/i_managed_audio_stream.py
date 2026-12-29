"""Abstract lifecycle handle for an opened hardware audio stream."""

from abc import ABC, abstractmethod


class IManagedAudioStream(ABC):
    """Abstract lifecycle handle for an opened hardware audio stream."""

    @abstractmethod
    def m_start(self) -> bool:
        """Begin audio callbacks."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_stop(self) -> bool:
        """Stop audio callbacks."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_close(self) -> bool:
        """Release underlying OS audio resources."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_is_active(self) -> bool:
        """Return True while audio stream is actively running."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_get_latency_ms(self) -> float:
        """Return the delay of the device and its buffer in ms (0.0 if unreported)."""
        try:
            return 0.0
        except Exception:
            return 0.0
        finally:
            pass

    @abstractmethod
    def m_get_capture_buffer_ms(self) -> float:
        """Return how long a microphone keeps sound for a late callback in ms (0.0 if unknown)."""
        try:
            return 0.0
        except Exception:
            return 0.0
        finally:
            pass
