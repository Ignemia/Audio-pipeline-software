"""Set-up of the shared-mode stream that plays silence."""

import ctypes

from src.audio.wasapi_audio_client import WasapiAudioClient
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_render_endpoint import WasapiRenderEndpoint
from src.win32 import ComTaskMemory


def Audio_Open_Render_Client(
    endpoint: WasapiRenderEndpoint,
) -> tuple[ctypes.c_void_p | None, ctypes.c_void_p | None, int]:
    """Return audio client, render client and buffer frames, or (None, None, 0)."""
    format_pointer: ctypes.c_void_p | None = None
    client_ptr: ctypes.c_void_p | None = None
    render_ptr: ctypes.c_void_p | None = None
    is_ready = False
    try:
        client_ptr = endpoint.m_activate_client()
        if client_ptr is None:
            return (None, None, 0)
        format_pointer = WasapiAudioClient.s_GetMixFormat(client_ptr)
        if format_pointer is None:
            return (None, None, 0)
        hr_init = WasapiAudioClient.s_Initialize(
            client_ptr, 0, WasapiLoopbackConstants.SILENT_KEEPER_BUFFER_HNS, format_pointer
        )
        if hr_init < 0:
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
        is_ready = hr_bs >= 0 and render_ptr is not None and buf_frames.value > 0
        return (client_ptr, render_ptr, buf_frames.value) if is_ready else (None, None, 0)
    except Exception:
        return (None, None, 0)
    finally:
        ComTaskMemory.s_Free(format_pointer)
        if not is_ready:
            WasapiComVtableCaller.s_ReleaseCom(render_ptr)
            WasapiComVtableCaller.s_ReleaseCom(client_ptr)
