"""COM helper functions for enumerating Core Audio render endpoints."""

import contextlib
import ctypes

from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_prop_variant_struct import WasapiPropVariantStruct
from src.audio.wasapi_property_key_struct import WasapiPropertyKeyStruct
from src.audio.wave_format_ex_struct import WaveFormatExStruct
from src.dsp_core import DspBaseConstants
from src.win32 import GuidStruct


def Audio_Read_Device_Id(dev_ptr: ctypes.c_void_p) -> str:
    """Read IMMDevice::GetId and free COM string memory."""
    str_ptr = ctypes.c_wchar_p()
    try:
        hresult = WasapiComVtableCaller.s_CallHr(
            dev_ptr,
            WasapiLoopbackConstants.SLOT_DEV_GET_ID,
            [ctypes.POINTER(ctypes.c_wchar_p)],
            [ctypes.byref(str_ptr)],
        )
        if hresult < 0 or not str_ptr.value:
            return ""
        return str_ptr.value
    except Exception:
        return ""
    finally:
        if str_ptr.value:
            with contextlib.suppress(Exception):
                ctypes.windll.ole32.CoTaskMemFree(str_ptr)


def Audio_Read_Default_Render_Id(enum_ptr: ctypes.c_void_p) -> str:
    """Return the endpoint ID of the Windows default speaker ('' when there is none)."""
    dev_ptr = ctypes.c_void_p()
    try:
        hresult = WasapiComVtableCaller.s_CallHr(
            enum_ptr,
            WasapiLoopbackConstants.SLOT_GET_DEFAULT_ENDPOINT,
            [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)],
            [
                WasapiLoopbackConstants.E_DATA_FLOW_RENDER,
                WasapiLoopbackConstants.E_ROLE_CONSOLE,
                ctypes.byref(dev_ptr),
            ],
        )
        if hresult < 0 or not dev_ptr.value:
            return ""
        return Audio_Read_Device_Id(dev_ptr)
    except Exception:
        return ""
    finally:
        WasapiComVtableCaller.s_ReleaseCom(dev_ptr)


def Audio_Read_Friendly_Name(dev_ptr: ctypes.c_void_p) -> str:
    """Read PKEY_Device_FriendlyName from IMMDevice property store."""
    prop_ptr = ctypes.c_void_p()
    prop_variant = WasapiPropVariantStruct()
    try:
        hresult = WasapiComVtableCaller.s_CallHr(
            dev_ptr,
            WasapiLoopbackConstants.SLOT_DEV_OPEN_PROPS,
            [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
            [WasapiLoopbackConstants.STGM_READ, ctypes.byref(prop_ptr)],
        )
        if hresult < 0 or not prop_ptr.value:
            return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME

        key = WasapiPropertyKeyStruct(
            fmtid=GuidStruct.s_FromUuidStr(
                WasapiLoopbackConstants.PKEY_FRIENDLY_NAME_GUID
            ),
            pid=WasapiLoopbackConstants.PKEY_FRIENDLY_NAME_PID,
        )
        hr_val = WasapiComVtableCaller.s_CallHr(
            prop_ptr,
            WasapiLoopbackConstants.SLOT_PROP_GET_VALUE,
            [ctypes.POINTER(WasapiPropertyKeyStruct), ctypes.POINTER(WasapiPropVariantStruct)],
            [ctypes.byref(key), ctypes.byref(prop_variant)],
        )
        if (
            hr_val >= 0
            and prop_variant.vt == WasapiLoopbackConstants.VT_LPWSTR
            and prop_variant.ptrVal
        ):
            return ctypes.wstring_at(prop_variant.ptrVal)
        return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
    except Exception:
        return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
    finally:
        with contextlib.suppress(Exception):
            ctypes.windll.ole32.PropVariantClear(ctypes.byref(prop_variant))
        WasapiComVtableCaller.s_ReleaseCom(prop_ptr)


def Audio_Probe_Mix_Format(dev_ptr: ctypes.c_void_p) -> tuple[int, int]:
    """Inspect native sample rate and channel count without starting loopback."""
    client_ptr = ctypes.c_void_p()
    fmt_ptr = ctypes.c_void_p()
    try:
        iid_ac = GuidStruct.s_FromUuidStr(WasapiLoopbackConstants.IID_IAUDIO_CLIENT)
        hresult = WasapiComVtableCaller.s_CallHr(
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
        if hresult < 0 or not client_ptr.value:
            return (
                DspBaseConstants.DEFAULT_SAMPLE_RATE,
                WasapiLoopbackConstants.FALLBACK_CHANNELS,
            )
        hr_fmt = WasapiComVtableCaller.s_CallHr(
            client_ptr,
            WasapiLoopbackConstants.SLOT_AC_GET_MIX_FORMAT,
            [ctypes.POINTER(ctypes.c_void_p)],
            [ctypes.byref(fmt_ptr)],
        )
        if hr_fmt < 0 or not fmt_ptr.value:
            return (
                DspBaseConstants.DEFAULT_SAMPLE_RATE,
                WasapiLoopbackConstants.FALLBACK_CHANNELS,
            )
        wfx = ctypes.cast(fmt_ptr, ctypes.POINTER(WaveFormatExStruct)).contents
        return (int(wfx.nSamplesPerSec), int(wfx.nChannels))
    except Exception:
        return (
            DspBaseConstants.DEFAULT_SAMPLE_RATE,
            WasapiLoopbackConstants.FALLBACK_CHANNELS,
        )
    finally:
        if fmt_ptr.value:
            with contextlib.suppress(Exception):
                ctypes.windll.ole32.CoTaskMemFree(fmt_ptr)
        WasapiComVtableCaller.s_ReleaseCom(client_ptr)
