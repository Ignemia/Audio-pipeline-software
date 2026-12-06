"""Raw ctypes COM vtable dispatcher avoiding third-party COM wrappers."""

import ctypes
import sys
from collections.abc import Sequence
from typing import Any

from src.audio.com_guard_constants import ComGuardConstants
from src.audio.wasapi_guid_struct import WasapiGuidStruct
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_core import ServiceResult, StatusCode


class WasapiComVtableCaller:
    """Invokes COM object vtable slots via ctypes without third-party COM wrappers."""

    @staticmethod
    def s_GetVtableFn(
        com_ptr: ctypes.c_void_p,
        slot_index: int,
        restype: Any,
        argtypes: Sequence[Any],
    ) -> Any:
        """Resolve typed WINFUNCTYPE / CFUNCTYPE bound to com_ptr's vtable slot."""
        try:
            vtable_ptr = ctypes.cast(
                com_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
            ).contents
            fn_addr = vtable_ptr[slot_index]
            winfunct = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
            proto = winfunct(restype, ctypes.c_void_p, *argtypes)
            return proto(fn_addr)
        except Exception as exc:
            raise RuntimeError(f"COM vtable slot lookup failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_CallHr(
        com_ptr: ctypes.c_void_p,
        slot_index: int,
        argtypes: Sequence[Any],
        args: list[object],
    ) -> int:
        """Invoke COM slot returning HRESULT integer."""
        try:
            fn = WasapiComVtableCaller.s_GetVtableFn(
                com_ptr, slot_index, ctypes.c_long, argtypes
            )
            if not callable(fn):
                return -1
            return int(fn(com_ptr, *args))  # pyre-ignore[29]
        except Exception:
            return -1
        finally:
            pass

    @staticmethod
    def s_ReleaseCom(com_ptr: ctypes.c_void_p | None) -> bool:
        """Safely invoke IUnknown::Release() if com_ptr is non-null."""
        try:
            if com_ptr is None or not getattr(com_ptr, "value", None):
                return False
            fn = WasapiComVtableCaller.c_GetReleaseFn(com_ptr)
            if fn is None or not callable(fn):
                return False
            fn(com_ptr)  # pyre-ignore[29]
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_GetReleaseFn(com_ptr: ctypes.c_void_p) -> Any:
        """Resolve IUnknown::Release slot safely."""
        try:
            return WasapiComVtableCaller.s_GetVtableFn(
                com_ptr, WasapiLoopbackConstants.SLOT_RELEASE, ctypes.c_ulong, []
            )
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_CreateDeviceEnumerator() -> ServiceResult[ctypes.c_void_p]:
        """CoCreateInstance(CLSID_MMDeviceEnumerator, IID_IMMDeviceEnumerator)."""
        try:
            if sys.platform != ComGuardConstants.PLATFORM_WIN32:
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_WINDOWS_ONLY, code=StatusCode.ERROR
                )
            clsid = WasapiGuidStruct.s_FromUuidStr(
                WasapiLoopbackConstants.CLSID_MM_DEVICE_ENUMERATOR
            )
            iid = WasapiGuidStruct.s_FromUuidStr(
                WasapiLoopbackConstants.IID_IMM_DEVICE_ENUMERATOR
            )
            out_ptr = ctypes.c_void_p()
            hr = int(
                ctypes.windll.ole32.CoCreateInstance(
                    ctypes.byref(clsid),
                    None,
                    WasapiLoopbackConstants.CLSCTX_ALL,
                    ctypes.byref(iid),
                    ctypes.byref(out_ptr),
                )
            )
            if hr < 0 or not out_ptr.value:
                return ServiceResult.s_Err(
                    f"CoCreateInstance failed: HRESULT=0x{hr & 0xFFFFFFFF:08X}"
                )
            return ServiceResult.s_Ok(out_ptr)
        except Exception as exc:
            return ServiceResult.s_Err(f"CoCreateInstance failed: {exc}")
        finally:
            pass
