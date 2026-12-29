"""In-memory audio stream stub exposing m_inject_samples() to simulate hardware callbacks."""

from collections.abc import Callable

import numpy as np

from src.audio import IManagedAudioStream


class MockManagedStream(IManagedAudioStream):
    """In-memory audio stream stub exposing m_inject_samples() to fake mic callbacks."""

    def __init__(self, callback: Callable[[np.ndarray, int, object, object], bool]) -> None:
        """Store audio callback handle and initialize stopped state."""
        try:
            self.__m_callback = callback
            self.__m_active: bool = False
            self.m_closed: bool = False
            self.m_latency_ms: float = 0.0
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Mark mock stream active."""
        try:
            self.__m_active = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Mark mock stream inactive."""
        try:
            self.__m_active = False
            return True
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Mark mock stream closed."""
        try:
            self.__m_active = False
            self.m_closed = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return active flag."""
        try:
            return self.__m_active
        except Exception:
            raise
        finally:
            pass

    def m_get_latency_ms(self) -> float:
        """Return the delay the test has set."""
        try:
            return self.m_latency_ms
        except Exception:
            raise
        finally:
            pass

    def m_inject_samples(self, samples: np.ndarray, status: object = None) -> bool:
        """Invoke the stream callback with synthetic input samples and PortAudio's flags."""
        try:
            return self.__m_callback(samples, int(samples.shape[0]), None, status)
        except Exception:
            raise
        finally:
            pass
