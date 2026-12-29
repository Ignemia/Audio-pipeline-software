"""One Windows speaker (IMMDevice): its id, its name, its format and its audio client."""

import contextlib
import ctypes

from src.audio.wasapi_audio_client import WasapiAudioClient
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_mix_format import WasapiMixFormat
from src.audio.wasapi_prop_variant_struct import WasapiPropVariantStruct
from src.audio.wasapi_property_key_struct import WasapiPropertyKeyStruct
from src.dsp_core import ServiceResult
from src.win32 import ComTaskMemory, GuidStruct


class WasapiRenderEndpoint:
    """Owns the device pointer until m_release. Use it inside one COM apartment."""

    def __init__(self, device_pointer: ctypes.c_void_p) -> None:
        """Take over a device pointer."""
        try:
            self.__m_device: ctypes.c_void_p | None = device_pointer
        except Exception as exc:
            raise RuntimeError(f"Failed initializing WasapiRenderEndpoint: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Open(endpoint_id: str) -> "ServiceResult[WasapiRenderEndpoint]":
        """Open a speaker by its id, or the Windows default speaker for DEFAULT_ENDPOINT_ID."""
        enumerator: ctypes.c_void_p | None = None
        try:
            created = WasapiComVtableCaller.s_CreateDeviceEnumerator()
            enumerator = created.m_get_data()
            if created.m_is_err() or enumerator is None:
                return created.m_as_error()
            endpoint = WasapiRenderEndpoint.s_Find(enumerator, endpoint_id)
            if endpoint is None:
                return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_OPEN_ENDPOINT_FAIL)
            return ServiceResult.s_Ok(endpoint)
        except Exception as exc:
            return ServiceResult.s_Err(f"{WasapiLoopbackConstants.MSG_OPEN_ENDPOINT_FAIL}: {exc}")
        finally:
            WasapiComVtableCaller.s_ReleaseCom(enumerator)

    @staticmethod
    def s_Find(enumerator: ctypes.c_void_p, endpoint_id: str) -> "WasapiRenderEndpoint | None":
        """Return the speaker from an open device enumerator, or None when there is none."""
        try:
            device_pointer = ctypes.c_void_p()
            if endpoint_id == WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID:
                hresult = WasapiComVtableCaller.s_CallHr(
                    enumerator,
                    WasapiLoopbackConstants.SLOT_GET_DEFAULT_ENDPOINT,
                    [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)],
                    [
                        WasapiLoopbackConstants.E_DATA_FLOW_RENDER,
                        WasapiLoopbackConstants.E_ROLE_CONSOLE,
                        ctypes.byref(device_pointer),
                    ],
                )
            else:
                hresult = WasapiComVtableCaller.s_CallHr(
                    enumerator,
                    WasapiLoopbackConstants.SLOT_GET_DEVICE,
                    [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p)],
                    [endpoint_id, ctypes.byref(device_pointer)],
                )
            if hresult < 0 or not device_pointer.value:
                return None
            return WasapiRenderEndpoint(device_pointer)
        except Exception:
            return None
        finally:
            pass

    def m_get_id(self) -> str:
        """Return the Windows endpoint id ('' when Windows does not answer)."""
        text_pointer = ctypes.c_wchar_p()
        try:
            if self.__m_device is None:
                return ""
            hresult = WasapiComVtableCaller.s_CallHr(
                self.__m_device,
                WasapiLoopbackConstants.SLOT_DEV_GET_ID,
                [ctypes.POINTER(ctypes.c_wchar_p)],
                [ctypes.byref(text_pointer)],
            )
            return (text_pointer.value or "") if hresult >= 0 else ""
        except Exception:
            return ""
        finally:
            ComTaskMemory.s_Free(text_pointer)

    def m_get_name(self) -> str:
        """Return the name Windows shows for the speaker."""
        store_pointer = ctypes.c_void_p()
        name_value: WasapiPropVariantStruct | None = None
        try:
            name_value = WasapiPropVariantStruct()
            if self.__m_device is None:
                return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
            hresult = WasapiComVtableCaller.s_CallHr(
                self.__m_device,
                WasapiLoopbackConstants.SLOT_DEV_OPEN_PROPS,
                [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
                [WasapiLoopbackConstants.STGM_READ, ctypes.byref(store_pointer)],
            )
            if hresult < 0 or not store_pointer.value:
                return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
            name_key = WasapiPropertyKeyStruct(
                fmtid=GuidStruct.s_FromUuidStr(WasapiLoopbackConstants.PKEY_FRIENDLY_NAME_GUID),
                pid=WasapiLoopbackConstants.PKEY_FRIENDLY_NAME_PID,
            )
            hresult = WasapiComVtableCaller.s_CallHr(
                store_pointer,
                WasapiLoopbackConstants.SLOT_PROP_GET_VALUE,
                [ctypes.POINTER(WasapiPropertyKeyStruct), ctypes.POINTER(WasapiPropVariantStruct)],
                [ctypes.byref(name_key), ctypes.byref(name_value)],
            )
            is_text = name_value.vt == WasapiLoopbackConstants.VT_LPWSTR and name_value.ptrVal
            if hresult >= 0 and is_text:
                return ctypes.wstring_at(name_value.ptrVal)
            return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
        except Exception:
            return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
        finally:
            if name_value is not None:
                with contextlib.suppress(Exception):
                    ctypes.windll.ole32.PropVariantClear(ctypes.byref(name_value))
            WasapiComVtableCaller.s_ReleaseCom(store_pointer)

    def m_activate_client(self) -> ctypes.c_void_p | None:
        """Return a new IAudioClient, which the caller releases; None when Windows refuses."""
        try:
            if self.__m_device is None:
                return None
            client_pointer = ctypes.c_void_p()
            interface_id = GuidStruct.s_FromUuidStr(WasapiLoopbackConstants.IID_IAUDIO_CLIENT)
            hresult = WasapiComVtableCaller.s_CallHr(
                self.__m_device,
                WasapiLoopbackConstants.SLOT_DEV_ACTIVATE,
                [
                    ctypes.POINTER(GuidStruct),
                    ctypes.c_uint32,
                    ctypes.c_void_p,
                    ctypes.POINTER(ctypes.c_void_p),
                ],
                [
                    ctypes.byref(interface_id),
                    WasapiLoopbackConstants.CLSCTX_ALL,
                    None,
                    ctypes.byref(client_pointer),
                ],
            )
            return client_pointer if hresult >= 0 and client_pointer.value else None
        except Exception:
            return None
        finally:
            pass

    def m_read_mix_format(self) -> WasapiMixFormat | None:
        """Ask the speaker for its format without opening it; None when it does not answer."""
        client: ctypes.c_void_p | None = None
        format_pointer: ctypes.c_void_p | None = None
        try:
            client = self.m_activate_client()
            if client is None:
                return None
            format_pointer = WasapiAudioClient.s_GetMixFormat(client)
            return WasapiMixFormat.s_Read(format_pointer) if format_pointer is not None else None
        except Exception:
            return None
        finally:
            ComTaskMemory.s_Free(format_pointer)
            WasapiComVtableCaller.s_ReleaseCom(client)

    def m_release(self) -> bool:
        """Give the device pointer back; safe to call twice."""
        try:
            device, self.__m_device = self.__m_device, None
            return WasapiComVtableCaller.s_ReleaseCom(device)
        except Exception:
            return False
        finally:
            pass
