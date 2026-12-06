"""Fake SoundDevice InputStream reporting mismatched 96 kHz sample rate."""

from collections.abc import Callable


class FakeInputStream:
    """Fake PortAudio InputStream stub simulating negotiated 96 kHz rate."""

    def __init__(self, **kwargs: object) -> None:
        """Initialize mismatched sample rate and expose sounddevice callbacks."""
        try:
            self.samplerate: int = 96000
            self.blocksize: object = kwargs.get("blocksize", 128)
            self.__m_callback: object = kwargs.get("callback")
            self.start: Callable[[], bool] = self.m_start
            self.stop: Callable[[], bool] = self.m_stop
            self.close: Callable[[], bool] = self.m_close
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """No-op stream start matching SoundDevice stream contract."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """No-op stream stop matching SoundDevice stream contract."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """No-op stream close matching SoundDevice stream contract."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass
