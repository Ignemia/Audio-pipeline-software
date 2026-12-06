"""Concrete IManagedAudioStream wrapper around sounddevice.InputStream."""

from typing import Any

from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.windows_com_apartment_scope import WindowsComApartmentScope


class SoundDeviceManagedStream(IManagedAudioStream):
    """Concrete IManagedAudioStream wrapper around sounddevice.InputStream."""

    def __init__(self, stream: object) -> None:
        """Wrap raw sounddevice stream handle."""
        try:
            self.__m_stream: Any = stream
        except Exception as exc:
            raise RuntimeError(f"Failed wrapping stream: {exc}") from exc
        finally:
            pass

    def m_start(self) -> bool:
        """Start PortAudio stream inside a COM-initialized thread scope."""
        try:
            with WindowsComApartmentScope():
                self.__m_stream.start()  # type: ignore[attr-defined]
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop PortAudio stream inside a COM-initialized thread scope."""
        try:
            with WindowsComApartmentScope():
                self.__m_stream.stop()  # type: ignore[attr-defined]
            return True
        except Exception:
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Close PortAudio stream inside a COM-initialized thread scope."""
        try:
            with WindowsComApartmentScope():
                self.__m_stream.close()  # type: ignore[attr-defined]
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return True when PortAudio stream is running."""
        try:
            with WindowsComApartmentScope():
                return bool(self.__m_stream.active)  # type: ignore[attr-defined]
        except Exception:
            return False
        finally:
            pass

