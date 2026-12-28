"""Open a render endpoint and activate its IAudioClient over the raw COM slots."""

import ctypes

from src.audio.wasapi_com_vtable_caller.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.win32 import GuidStruct


def Audio_Resolve_Device_Ptr(enum_ptr: ctypes.c_void_p, endpoint_id: str) -> ctypes.c_void_p | None:
    """Resolve IMMDevice COM pointer for explicit endpoint ID or OS default render."""
    try:
        dev_ptr = ctypes.c_void_p()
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
            return None
        return dev_ptr
    except Exception:
        return None
    finally:
        pass


def Audio_Activate_Audio_Client(dev_ptr: ctypes.c_void_p) -> ctypes.c_void_p | None:
    """Activate IAudioClient on an already resolved IMMDevice."""
    try:
        client_ptr = ctypes.c_void_p()
        iid_ac = GuidStruct.s_FromUuidStr(WasapiLoopbackConstants.IID_IAUDIO_CLIENT)
        hr_act = WasapiComVtableCaller.s_CallHr(
            dev_ptr,
            WasapiLoopbackConstants.SLOT_DEV_ACTIVATE,
            [
                ctypes.POINTER(GuidStruct),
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
            return None
        return client_ptr
    except Exception:
        return None
    finally:
        pass
