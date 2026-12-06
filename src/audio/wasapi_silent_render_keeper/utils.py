"""COM initialization helper for companion shared-mode silent render streams."""

import ctypes

from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_guid_struct import WasapiGuidStruct
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants


def Audio_Resolve_Render_Client(
    enum_ptr: ctypes.c_void_p,
    endpoint_id: str,
) -> tuple[ctypes.c_void_p | None, ctypes.c_void_p | None, int]:
    """Open endpoint, activate IAudioClient, initialize silent render, and return handles."""
    dev_ptr = ctypes.c_void_p()
    fmt_ptr = ctypes.c_void_p()
    client_ptr = ctypes.c_void_p()
    render_ptr = ctypes.c_void_p()
    try:
        if endpoint_id in ("", WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID):
            hr_dev = WasapiComVtableCaller.s_CallHr(
                enum_ptr,
                WasapiLoopbackConstants.SLOT_GET_DEFAULT_ENDPOINT,
                [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)],
                [
                    WasapiLoopbackConstants.E_DATA_FLOW_RENDER,
                    WasapiLoopbackConstants.E_ROLE_CONSOLE,
                    ctypes.byref(dev_ptr),
                ],
            )
        else:
            hr_dev = WasapiComVtableCaller.s_CallHr(
                enum_ptr,
                WasapiLoopbackConstants.SLOT_GET_DEVICE,
                [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p)],
                [endpoint_id, ctypes.byref(dev_ptr)],
            )
        if hr_dev < 0 or not dev_ptr.value:
            return (None, None, 0)

        iid_ac = WasapiGuidStruct.s_FromUuidStr(WasapiLoopbackConstants.IID_IAUDIO_CLIENT)
        hr_act = WasapiComVtableCaller.s_CallHr(
            dev_ptr,
            WasapiLoopbackConstants.SLOT_DEV_ACTIVATE,
            [
                ctypes.POINTER(WasapiGuidStruct),
                ctypes.c_uint32,
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_void_p),
            ],
            [
                ctypes.byref(iid_ac),
                WasapiLoopbackConstants.CLSCTX_ALL,
                None,
                ctypes.byref(client_ptr),
            ],
        )
        if hr_act < 0 or not client_ptr.value:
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

        hr_init = WasapiComVtableCaller.s_CallHr(
            client_ptr,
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
                0,
                WasapiLoopbackConstants.SILENT_KEEPER_BUFFER_HNS,
                0,
                fmt_ptr,
                None,
            ],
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
        iid_rc = WasapiGuidStruct.s_FromUuidStr(WasapiLoopbackConstants.IID_IAUDIO_RENDER_CLIENT)
        hr_rc = WasapiComVtableCaller.s_CallHr(
            client_ptr,
            WasapiLoopbackConstants.SLOT_AC_GET_SERVICE,
            [ctypes.POINTER(WasapiGuidStruct), ctypes.POINTER(ctypes.c_void_p)],
            [ctypes.byref(iid_rc), ctypes.byref(render_ptr)],
        )
        if hr_bs < 0 or hr_rc < 0 or not render_ptr.value or buf_frames.value == 0:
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
