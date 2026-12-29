"""The IAudioClient calls that loopback capture and silent render both make."""

import ctypes

from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.win32 import GuidStruct


class WasapiAudioClient:
    """Spells the raw slot numbers and argument types of IAudioClient once.

    A wrong argument type can crash the process. Call inside a COM apartment.
    """

    @staticmethod
    def s_Initialize(
        client_pointer: ctypes.c_void_p,
        stream_flags: int,
        buffer_duration_hns: int,
        format_pointer: ctypes.c_void_p,
    ) -> int:
        """Initialize the client in shared mode; returns the HRESULT."""
        try:
            return WasapiComVtableCaller.s_CallHr(
                client_pointer,
                WasapiLoopbackConstants.SLOT_AC_INITIALIZE,
                [
                    ctypes.c_int,
                    ctypes.c_uint32,
                    ctypes.c_int64,
                    ctypes.c_int64,
                    ctypes.c_void_p,
                    ctypes.c_void_p,
                ],
                [
                    WasapiLoopbackConstants.AUDCLNT_SHAREMODE_SHARED,
                    stream_flags,
                    buffer_duration_hns,
                    0,
                    format_pointer,
                    None,
                ],
            )
        except Exception:
            return -1
        finally:
            pass

    @staticmethod
    def s_GetMixFormat(client_pointer: ctypes.c_void_p) -> ctypes.c_void_p | None:
        """Return the format Windows mixes in, or None; the caller frees it as COM task memory."""
        try:
            format_pointer = ctypes.c_void_p()
            hresult = WasapiComVtableCaller.s_CallHr(
                client_pointer,
                WasapiLoopbackConstants.SLOT_AC_GET_MIX_FORMAT,
                [ctypes.POINTER(ctypes.c_void_p)],
                [ctypes.byref(format_pointer)],
            )
            return format_pointer if hresult >= 0 and format_pointer.value else None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_GetService(
        client_pointer: ctypes.c_void_p, interface_id: str
    ) -> ctypes.c_void_p | None:
        """Return the service interface of an initialized client, or None."""
        try:
            identifier = GuidStruct.s_FromUuidStr(interface_id)
            service_pointer = ctypes.c_void_p()
            hresult = WasapiComVtableCaller.s_CallHr(
                client_pointer,
                WasapiLoopbackConstants.SLOT_AC_GET_SERVICE,
                [ctypes.POINTER(GuidStruct), ctypes.POINTER(ctypes.c_void_p)],
                [ctypes.byref(identifier), ctypes.byref(service_pointer)],
            )
            if hresult < 0 or not service_pointer.value:
                return None
            return service_pointer
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_Start(client_pointer: ctypes.c_void_p) -> int:
        """Start the stream; returns the HRESULT."""
        try:
            return WasapiComVtableCaller.s_CallHr(
                client_pointer, WasapiLoopbackConstants.SLOT_AC_START, [], []
            )
        except Exception:
            return -1
        finally:
            pass

    @staticmethod
    def s_Stop(client_pointer: ctypes.c_void_p) -> int:
        """Stop the stream; returns the HRESULT."""
        try:
            return WasapiComVtableCaller.s_CallHr(
                client_pointer, WasapiLoopbackConstants.SLOT_AC_STOP, [], []
            )
        except Exception:
            return -1
        finally:
            pass
