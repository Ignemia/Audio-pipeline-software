"""Concrete IManagedAudioStream wrapper around a sounddevice input or output stream."""

import math
import threading
import weakref
from typing import Any, ClassVar

from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.dsp_math import DspConstants
from src.win32 import WindowsComApartmentScope


class SoundDeviceManagedStream(IManagedAudioStream):
    """Concrete IManagedAudioStream wrapper around a sounddevice input or output stream.

    PortAudio frees the stream while it closes it, so m_is_active and m_close exclude each other:
    a status request can ask from any thread without reading freed memory.

    PortAudio also frees every open stream when it is re-initialised. Whoever opens a stream or
    re-initialises PortAudio holds LIBRARY_LOCK, and nobody re-initialises it while
    s_HasOpenStream is true.
    """

    LIBRARY_LOCK: ClassVar[threading.RLock] = threading.RLock()
    OPEN_STREAMS: ClassVar["weakref.WeakSet[SoundDeviceManagedStream]"] = weakref.WeakSet()

    def __init__(self, stream: object) -> None:
        """Wrap raw sounddevice stream handle."""
        try:
            self.__m_stream: Any = stream
            self.__m_close_lock: threading.Lock = threading.Lock()
            self.__m_is_open: bool = True
            with SoundDeviceManagedStream.LIBRARY_LOCK:
                SoundDeviceManagedStream.OPEN_STREAMS.add(self)
        except Exception as exc:
            raise RuntimeError(f"Failed wrapping stream: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_HasOpenStream() -> bool:
        """Return True while any stream of this process is not closed yet."""
        try:
            with SoundDeviceManagedStream.LIBRARY_LOCK:
                return any(
                    stream.__m_is_open for stream in SoundDeviceManagedStream.OPEN_STREAMS
                )
        except Exception:
            return True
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
            with WindowsComApartmentScope(), self.__m_close_lock:
                self.__m_stream.close()  # type: ignore[attr-defined]
            return True
        except Exception:
            return False
        finally:
            self.__m_is_open = False

    def m_is_active(self) -> bool:
        """Return True when PortAudio stream is running; waits while it is being closed."""
        try:
            with WindowsComApartmentScope(), self.__m_close_lock:
                return bool(self.__m_stream.active)  # type: ignore[attr-defined]
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_ms(self) -> float:
        """Return the delay PortAudio reports for the open stream (0.0 if unreported)."""
        try:
            latency_s = float(self.__m_stream.latency)  # type: ignore[attr-defined]
            if not math.isfinite(latency_s) or latency_s < 0.0:
                return 0.0
            latency_ms = latency_s * DspConstants.MS_PER_SEC
            if not math.isfinite(latency_ms) or latency_ms < 0.0:
                return 0.0
            return latency_ms
        except Exception:
            return 0.0
        finally:
            pass
