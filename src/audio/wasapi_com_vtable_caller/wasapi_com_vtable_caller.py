"""COM calls for Windows audio."""

import ctypes
import sys

from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_core import ServiceResult, StatusCode
from src.win32 import ComGuardConstants, ComMethodCaller, GuidStruct


class WasapiComVtableCaller(ComMethodCaller):
    """Adds the entry point of the Windows audio devices to the general COM calls."""

    @staticmethod
    def s_FormatHresult(hresult: int) -> str:
        """Return an HRESULT the way Windows documents it, as 0x followed by eight digits."""
        try:
            return f"0x{hresult & 0xFFFFFFFF:08X}"
        except Exception:
            return str(hresult)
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
            class_guid = GuidStruct.s_FromUuidStr(
                WasapiLoopbackConstants.CLSID_MM_DEVICE_ENUMERATOR
            )
            interface_guid = GuidStruct.s_FromUuidStr(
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
                code = WasapiComVtableCaller.s_FormatHresult(hresult)
                return ServiceResult.s_Err(f"CoCreateInstance failed: HRESULT={code}")
            return ServiceResult.s_Ok(enumerator_pointer)
        except Exception as exc:
            return ServiceResult.s_Err(f"CoCreateInstance failed: {exc}")
        finally:
            pass
