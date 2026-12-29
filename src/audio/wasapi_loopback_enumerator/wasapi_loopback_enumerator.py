"""Enumerates active Windows audio render endpoints via Core Audio COM."""

import ctypes
import sys

from src.audio.loopback_device_info import LoopbackDeviceInfo
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_mix_format import WasapiMixFormat
from src.audio.wasapi_render_endpoint import WasapiRenderEndpoint
from src.dsp_core import ServiceResult
from src.win32 import WindowsComApartmentScope


class WasapiLoopbackEnumerator:
    """Enumerates active Windows audio render endpoints via Core Audio COM."""

    def m_enumerate_render_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Query active Windows render endpoints safely inside WindowsComApartmentScope."""
        try:
            if sys.platform != "win32":
                return ServiceResult.s_Ok([])

            with WindowsComApartmentScope():
                coll_ptr = ctypes.c_void_p()
                enum_ptr: ctypes.c_void_p | None = None
                try:
                    enum_res = WasapiComVtableCaller.s_CreateDeviceEnumerator()
                    enum_ptr = enum_res.m_get_data()
                    if enum_res.m_is_err() or enum_ptr is None:
                        return enum_res.m_as_error([])

                    default_id = self.c_ReadDefaultId(enum_ptr)
                    hr_col = WasapiComVtableCaller.s_CallHr(
                        enum_ptr,
                        WasapiLoopbackConstants.SLOT_ENUM_ENDPOINTS,
                        [ctypes.c_int, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
                        [
                            WasapiLoopbackConstants.E_DATA_FLOW_RENDER,
                            WasapiLoopbackConstants.DEVICE_STATE_ACTIVE,
                            ctypes.byref(coll_ptr),
                        ],
                    )
                    if hr_col < 0 or not coll_ptr.value:
                        return self.c_ScanError(hr_col)

                    count = ctypes.c_uint32(0)
                    hr_count = WasapiComVtableCaller.s_CallHr(
                        coll_ptr,
                        WasapiLoopbackConstants.SLOT_COLL_GET_COUNT,
                        [ctypes.POINTER(ctypes.c_uint32)],
                        [ctypes.byref(count)],
                    )
                    if hr_count < 0:
                        return self.c_ScanError(hr_count)

                    devices: list[LoopbackDeviceInfo] = []
                    for idx in range(count.value):
                        item_ptr = ctypes.c_void_p()
                        hr_item = WasapiComVtableCaller.s_CallHr(
                            coll_ptr,
                            WasapiLoopbackConstants.SLOT_COLL_ITEM,
                            [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
                            [idx, ctypes.byref(item_ptr)],
                        )
                        if hr_item < 0 or not item_ptr.value:
                            continue
                        devices.append(
                            self.c_Describe(WasapiRenderEndpoint(item_ptr), default_id)
                        )

                    devices.sort(
                        key=lambda device: (
                            0 if device.m_is_default else 1,
                            device.m_name.lower(),
                        )
                    )
                    return ServiceResult.s_Ok(devices)
                finally:
                    WasapiComVtableCaller.s_ReleaseCom(coll_ptr)
                    WasapiComVtableCaller.s_ReleaseCom(enum_ptr)
        except Exception as exc:
            return ServiceResult.s_Err(
                WasapiLoopbackConstants.MSG_SCAN_ERROR.format(error=exc), data=[]
            )
        finally:
            pass

    @staticmethod
    def c_ScanError(hresult: int) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Return the error of a scan that Windows refused, with its code."""
        try:
            code = WasapiComVtableCaller.s_FormatHresult(hresult)
            return ServiceResult.s_Err(
                WasapiLoopbackConstants.MSG_SCAN_FAIL.format(code=code), data=[]
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                WasapiLoopbackConstants.MSG_SCAN_ERROR.format(error=exc), data=[]
            )
        finally:
            pass

    @staticmethod
    def c_Describe(endpoint: WasapiRenderEndpoint, default_id: str) -> LoopbackDeviceInfo:
        """Read what the page shows of one speaker, then release it."""
        try:
            endpoint_id = endpoint.m_get_id()
            mix: WasapiMixFormat | None = endpoint.m_read_mix_format()
            return LoopbackDeviceInfo(
                m_endpoint_id=endpoint_id,
                m_name=endpoint.m_get_name(),
                m_sample_rate=mix.m_sample_rate if mix else None,
                m_channels=mix.m_channels if mix else None,
                m_is_default=bool(default_id and endpoint_id == default_id),
            )
        except Exception as exc:
            raise RuntimeError(f"Speaker cannot be described: {exc}") from exc
        finally:
            endpoint.m_release()

    @staticmethod
    def c_ReadDefaultId(enumerator: ctypes.c_void_p) -> str:
        """Return the id of the Windows default speaker ('' when there is none)."""
        endpoint: WasapiRenderEndpoint | None = None
        try:
            endpoint = WasapiRenderEndpoint.s_Find(
                enumerator, WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            )
            return endpoint.m_get_id() if endpoint is not None else ""
        except Exception:
            return ""
        finally:
            if endpoint is not None:
                endpoint.m_release()

    def m_get_default_endpoint_id(self) -> str:
        """Return the ID of the default speaker without scanning the others ('' if unknown)."""
        try:
            if sys.platform != "win32":
                return ""
            with WindowsComApartmentScope():
                enum_ptr = WasapiComVtableCaller.s_CreateDeviceEnumerator().m_get_data()
                if enum_ptr is None:
                    return ""
                try:
                    return self.c_ReadDefaultId(enum_ptr)
                finally:
                    WasapiComVtableCaller.s_ReleaseCom(enum_ptr)
        except Exception:
            return ""
        finally:
            pass

