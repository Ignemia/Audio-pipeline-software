"""The PortAudio library of this process, loaded late through the sounddevice package."""

import threading
from typing import Any, ClassVar

from src.audio.audio_engine_constants import AudioEngineConstants


class PortAudioLibrary:
    """The sounddevice package, imported on first use, and the lock that guards PortAudio.

    PortAudio frees every open stream when it is re-initialised. Whoever opens a stream or
    re-initialises PortAudio holds LOCK.
    """

    LOCK: ClassVar[threading.RLock] = threading.RLock()

    def __init__(self, replacement: Any | None = None) -> None:
        """Take an optional stand-in for the package, for tests without audio hardware."""
        try:
            self.__m_replacement: Any | None = replacement
        except Exception as exc:
            raise RuntimeError(f"Failed initializing PortAudioLibrary: {exc}") from exc
        finally:
            pass

    def m_load(self) -> Any:
        """Return the package or its stand-in; raises ImportError where PortAudio is missing."""
        try:
            if self.__m_replacement is not None:
                return self.__m_replacement
            import sounddevice as sd

            return sd
        except Exception as exc:
            reason = AudioEngineConstants.MSG_SOUNDDEVICE_IMPORT_FAILED.format(error=exc)
            raise ImportError(reason) from exc
        finally:
            pass
