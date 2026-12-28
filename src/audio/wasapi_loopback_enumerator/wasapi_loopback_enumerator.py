"""Enumerates active Windows audio render endpoints via Core Audio COM."""

import ctypes
import sys

from src.audio.loopback_device_info import LoopbackDeviceInfo
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_loopback_enumerator.utils import (
    Audio_Probe_Mix_Format,
    Audio_Read_Default_Render_Id,
    Audio_Read_Device_Id,
    Audio_Read_Friendly_Name,
)
from src.dsp_core import ServiceResult
from src.win32 import ComGuardConstants, WindowsComApartmentScope


class WasapiLoopbackEnumerator:
    """Enumerates active Windows audio render endpoints via Core Audio COM."""

    def m_enumerate_render_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Query active Windows render endpoints safely inside WindowsComApartmentScope."""
        try:
            if sys.platform != ComGuardConstants.PLATFORM_WIN32:
                return ServiceResult.s_Ok([])

            with WindowsComApartmentScope():
                coll_ptr = ctypes.c_void_p()
                enum_ptr: ctypes.c_void_p | None = None
                try:
                    enum_res = WasapiComVtableCaller.s_CreateDeviceEnumerator()
                    enum_ptr = enum_res.m_get_data()
                    if enum_res.m_is_err() or enum_ptr is None:
                        return ServiceResult.s_Err(enum_res.m_get_message(), data=[])

                    default_id = Audio_Read_Default_Render_Id(enum_ptr)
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
                        return ServiceResult.s_Ok([])

                    count = ctypes.c_uint32(0)
                    WasapiComVtableCaller.s_CallHr(
                        coll_ptr,
                        WasapiLoopbackConstants.SLOT_COLL_GET_COUNT,
                        [ctypes.POINTER(ctypes.c_uint32)],
                        [ctypes.byref(count)],
                    )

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
                        try:
                            dev_id = Audio_Read_Device_Id(item_ptr)
                            name = Audio_Read_Friendly_Name(item_ptr)
                            sample_rate, channels = Audio_Probe_Mix_Format(item_ptr)
                            devices.append(
                                LoopbackDeviceInfo(
                                    endpoint_id=dev_id,
                                    name=name,
                                    sample_rate=sample_rate,
                                    channels=channels,
                                    is_default=bool(default_id and dev_id == default_id),
                                )
                            )
                        finally:
                            WasapiComVtableCaller.s_ReleaseCom(item_ptr)

                    devices.sort(
                        key=lambda device: (
                            0 if device.m_is_default() else 1,
                            device.m_get_name().lower(),
                        )
                    )
                    return ServiceResult.s_Ok(devices)
                finally:
                    WasapiComVtableCaller.s_ReleaseCom(coll_ptr)
                    WasapiComVtableCaller.s_ReleaseCom(enum_ptr)
        except Exception as exc:
            return ServiceResult.s_Err(f"WASAPI render scan error: {exc}", data=[])
        finally:
            pass

    def m_get_default_endpoint_id(self) -> str:
        """Return the ID of the default speaker without scanning the others ('' if unknown)."""
        try:
            if sys.platform != ComGuardConstants.PLATFORM_WIN32:
                return ""
            with WindowsComApartmentScope():
                enum_ptr = WasapiComVtableCaller.s_CreateDeviceEnumerator().m_get_data()
                if enum_ptr is None:
                    return ""
                try:
                    return Audio_Read_Default_Render_Id(enum_ptr)
                finally:
                    WasapiComVtableCaller.s_ReleaseCom(enum_ptr)
        except Exception:
            return ""
        finally:
            pass

