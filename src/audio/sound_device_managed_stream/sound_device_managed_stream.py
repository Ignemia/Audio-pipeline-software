"""Concrete IManagedAudioStream wrapper around a sounddevice input or output stream."""

import math
import threading
import weakref
from typing import Any, ClassVar

from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.port_audio_library import PortAudioLibrary
from src.dsp_core import TimeUnitConstants
from src.win32 import WindowsComApartmentScope


class SoundDeviceManagedStream(IManagedAudioStream):
    """Concrete IManagedAudioStream wrapper around a sounddevice input or output stream.

    PortAudio frees the stream while it closes it, so m_is_active and m_close exclude each other:
    a status request can ask from any thread without reading freed memory.

    PortAudio also frees every open stream when it is re-initialised. Whoever opens a stream or
    re-initialises PortAudio holds PortAudioLibrary.LOCK, and nobody re-initialises it while
    s_HasOpenStream is true.
    """

    OPEN_STREAMS: ClassVar["weakref.WeakSet[SoundDeviceManagedStream]"] = weakref.WeakSet()

    def __init__(self, stream: object, reserve_ms: float | None = None) -> None:
        """Wrap raw sounddevice stream handle.

        reserve_ms is the part of the buffer that stays empty as long as every callback is in time.
        Give it only for a stream that reports its whole buffer, which a WASAPI microphone does.
        """
        try:
            self.__m_stream: Any = stream
            self.__m_reserve_ms: float | None = reserve_ms
            self.__m_close_lock: threading.Lock = threading.Lock()
            self.__m_is_open: bool = True
            with PortAudioLibrary.LOCK:
                SoundDeviceManagedStream.OPEN_STREAMS.add(self)
        except Exception as exc:
            raise RuntimeError(f"Failed wrapping stream: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_HasOpenStream() -> bool:
        """Return True while any stream of this process is not closed yet."""
        try:
            with PortAudioLibrary.LOCK:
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
                self.__m_stream.start()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop PortAudio stream inside a COM-initialized thread scope; False when it refuses.

        A stream that has already ended, as an unplugged device leaves it, counts as stopped.
        """
        try:
            with WindowsComApartmentScope():
                self.__m_stream.stop(ignore_errors=False)
            return True
        except Exception as exc:  # sounddevice puts PortAudio's error number behind the text
            return AudioEngineConstants.PORT_AUDIO_ALREADY_STOPPED in exc.args
        finally:
            pass

    def m_close(self) -> bool:
        """Close PortAudio stream inside a COM-initialized thread scope; False when it refuses."""
        try:
            with WindowsComApartmentScope(), self.__m_close_lock:
                self.__m_stream.close(ignore_errors=False)
            return True
        except Exception:
            return False
        finally:
            self.__m_is_open = False

    def m_is_active(self) -> bool:
        """Return True when PortAudio stream is running; waits while it is being closed."""
        try:
            with WindowsComApartmentScope(), self.__m_close_lock:
                return bool(self.__m_stream.active)
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_ms(self) -> float:
        """Return the delay PortAudio reports for the open stream (0.0 if unreported).

        The reserve in the buffer delays nothing and is left out.
        """
        try:
            return max(0.0, self.__m_read_latency_ms() - (self.__m_reserve_ms or 0.0))
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_capture_buffer_ms(self) -> float:
        """Return how long a WASAPI microphone keeps sound for a late callback, else 0.0."""
        try:
            return 0.0 if self.__m_reserve_ms is None else self.__m_read_latency_ms()
        except Exception:
            return 0.0
        finally:
            pass

    def __m_read_latency_ms(self) -> float:
        """Return PortAudio's own figure in ms; 0.0 when it is missing or makes no sense."""
        try:
            latency_s = float(self.__m_stream.latency)
            if not math.isfinite(latency_s) or latency_s < 0.0:
                return 0.0
            return latency_s * TimeUnitConstants.MS_PER_SEC
        except Exception:
            return 0.0
        finally:
            pass
