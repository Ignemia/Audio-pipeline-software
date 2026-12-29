"""In-memory audio stream that calls back only while it runs, as PortAudio does."""

from collections.abc import Callable

import numpy as np

from src.audio import IManagedAudioStream


class MockManagedStream(IManagedAudioStream):
    """In-memory audio stream: m_inject_samples() plays the driver that calls back."""

    def __init__(self, callback: Callable[[np.ndarray, int, object, object], bool]) -> None:
        """Store audio callback handle and initialize stopped state."""
        try:
            self.__m_callback = callback
            self.__m_active: bool = False
            self.m_closed: bool = False
            self.m_latency_ms: float = 0.0
            self.m_capture_buffer_ms: float = 0.0
            self.m_is_start_refused: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Run, unless the start is refused or the stream is closed."""
        try:
            if self.m_is_start_refused or self.m_closed:
                return False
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

    def m_get_capture_buffer_ms(self) -> float:
        """Return how long the driver keeps sound, as the test has set it."""
        try:
            return self.m_capture_buffer_ms
        except Exception:
            raise
        finally:
            pass

    def m_inject_samples(self, samples: np.ndarray, status: object = None) -> bool:
        """Call back with the samples and flags; False while the stream does not run."""
        try:
            if not self.__m_active:
                return False
            return self.__m_callback(samples, int(samples.shape[0]), None, status)
        except Exception:
            raise
        finally:
            pass
