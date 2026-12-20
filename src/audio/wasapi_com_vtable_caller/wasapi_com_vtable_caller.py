"""Raw ctypes COM vtable dispatcher avoiding third-party COM wrappers."""

import ctypes
import sys
from collections.abc import Callable, Sequence
from typing import Any, cast

from src.audio.com_guard_constants import ComGuardConstants
from src.audio.wasapi_guid_struct import WasapiGuidStruct
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_core import ServiceResult, StatusCode


class WasapiComVtableCaller:
    """Invokes COM object vtable slots via ctypes without third-party COM wrappers."""

    @staticmethod
    def s_GetVtableFn(
        com_object_pointer: ctypes.c_void_p,
        slot_index: int,
        return_type: Any,
        argument_types: Sequence[Any],
    ) -> Any:
        """Resolve a typed WINFUNCTYPE / CFUNCTYPE bound to the object's vtable slot."""
        try:
            vtable_pointer = ctypes.cast(
                com_object_pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
            ).contents
            slot_function_address = vtable_pointer[slot_index]
            prototype_factory = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
            slot_prototype = prototype_factory(
                return_type, ctypes.c_void_p, *argument_types
            )
            return slot_prototype(slot_function_address)
        except Exception as exc:
            raise RuntimeError(f"COM vtable slot lookup failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_CallHr(
        com_object_pointer: ctypes.c_void_p,
        slot_index: int,
        argument_types: Sequence[Any],
        call_arguments: list[object],
    ) -> int:
        """Invoke a COM slot that returns an HRESULT integer (-1 on any failure)."""
        try:
            slot_function = WasapiComVtableCaller.s_GetVtableFn(
                com_object_pointer, slot_index, ctypes.c_long, argument_types
            )
            if not callable(slot_function):
                return -1
            callable_slot = cast(Callable[..., int], slot_function)
            return callable_slot(com_object_pointer, *call_arguments)
        except Exception:
            return -1
        finally:
            pass

    @staticmethod
    def s_ReleaseCom(com_object_pointer: ctypes.c_void_p | None) -> bool:
        """Safely invoke IUnknown::Release() if the pointer is non-null."""
        try:
            if com_object_pointer is None or not getattr(
                com_object_pointer, "value", None
            ):
                return False
            release_function = WasapiComVtableCaller.c_GetReleaseFn(com_object_pointer)
            if release_function is None or not callable(release_function):
                return False
            callable_release = cast(Callable[..., int], release_function)
            callable_release(com_object_pointer)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_GetReleaseFn(com_object_pointer: ctypes.c_void_p) -> Any:
        """Resolve the IUnknown::Release slot function, or None if it cannot be resolved."""
        try:
            return WasapiComVtableCaller.s_GetVtableFn(
                com_object_pointer,
                WasapiLoopbackConstants.SLOT_RELEASE,
                ctypes.c_ulong,
                [],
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
            class_guid = WasapiGuidStruct.s_FromUuidStr(
                WasapiLoopbackConstants.CLSID_MM_DEVICE_ENUMERATOR
            )
            interface_guid = WasapiGuidStruct.s_FromUuidStr(
                WasapiLoopbackConstants.IID_IMM_DEVICE_ENUMERATOR
            )
            enumerator_pointer = ctypes.c_void_p()
            hresult = int(
                ctypes.windll.ole32.CoCreateInstance(
                    ctypes.byref(class_guid),
                    None,
                    WasapiLoopbackConstants.CLSCTX_ALL,
                    ctypes.byref(interface_guid),
                    ctypes.byref(enumerator_pointer),
                )
            )
            if hresult < 0 or not enumerator_pointer.value:
                return ServiceResult.s_Err(
                    f"CoCreateInstance failed: HRESULT=0x{hresult & 0xFFFFFFFF:08X}"
                )
            return ServiceResult.s_Ok(enumerator_pointer)
        except Exception as exc:
            return ServiceResult.s_Err(f"CoCreateInstance failed: {exc}")
        finally:
            pass
