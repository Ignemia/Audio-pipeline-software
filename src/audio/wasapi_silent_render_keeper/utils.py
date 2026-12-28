"""COM initialization helper for companion shared-mode silent render streams."""

import ctypes

from src.audio.wasapi_audio_client import WasapiAudioClient
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_com_vtable_caller.utils import (
    Audio_Activate_Audio_Client,
    Audio_Resolve_Device_Ptr,
)
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants


def Audio_Resolve_Render_Client(
    enum_ptr: ctypes.c_void_p,
    endpoint_id: str,
) -> tuple[ctypes.c_void_p | None, ctypes.c_void_p | None, int]:
    """Open endpoint, activate IAudioClient, initialize silent render, and return handles."""
    dev_ptr: ctypes.c_void_p | None = None
    fmt_ptr = ctypes.c_void_p()
    client_ptr: ctypes.c_void_p | None = None
    render_ptr: ctypes.c_void_p | None = None
    try:
        dev_ptr = Audio_Resolve_Device_Ptr(enum_ptr, endpoint_id)
        if dev_ptr is None:
            return (None, None, 0)

        client_ptr = Audio_Activate_Audio_Client(dev_ptr)
        if client_ptr is None:
            return (None, None, 0)

        hr_fmt = WasapiComVtableCaller.s_CallHr(
            client_ptr,
            WasapiLoopbackConstants.SLOT_AC_GET_MIX_FORMAT,
            [ctypes.POINTER(ctypes.c_void_p)],
            [ctypes.byref(fmt_ptr)],
        )
        if hr_fmt < 0 or not fmt_ptr.value:
            WasapiComVtableCaller.s_ReleaseCom(client_ptr)
            return (None, None, 0)

        hr_init = WasapiAudioClient.s_Initialize(
            client_ptr, 0, WasapiLoopbackConstants.SILENT_KEEPER_BUFFER_HNS, fmt_ptr
        )
        if hr_init < 0:
            WasapiComVtableCaller.s_ReleaseCom(client_ptr)
            return (None, None, 0)

        buf_frames = ctypes.c_uint32(0)
        hr_bs = WasapiComVtableCaller.s_CallHr(
            client_ptr,
            WasapiLoopbackConstants.SLOT_AC_GET_BUFFER_SIZE,
            [ctypes.POINTER(ctypes.c_uint32)],
            [ctypes.byref(buf_frames)],
        )
        render_ptr = WasapiAudioClient.s_GetService(
            client_ptr, WasapiLoopbackConstants.IID_IAUDIO_RENDER_CLIENT
        )
        if hr_bs < 0 or render_ptr is None or buf_frames.value == 0:
            WasapiComVtableCaller.s_ReleaseCom(render_ptr)
            WasapiComVtableCaller.s_ReleaseCom(client_ptr)
            return (None, None, 0)
        return (client_ptr, render_ptr, buf_frames.value)
    except Exception:
        WasapiComVtableCaller.s_ReleaseCom(render_ptr)
        WasapiComVtableCaller.s_ReleaseCom(client_ptr)
        return (None, None, 0)
    finally:
        if fmt_ptr.value:
            ctypes.windll.ole32.CoTaskMemFree(fmt_ptr)
        WasapiComVtableCaller.s_ReleaseCom(dev_ptr)
