"""Windows PROPERTYKEY ctypes structure definition."""

import ctypes

from src.audio.wasapi_guid_struct import WasapiGuidStruct


class WasapiPropertyKeyStruct(ctypes.Structure):
    """Windows PROPERTYKEY struct (GUID fmtid + DWORD pid)."""

    _fields_ = [
        ("fmtid", WasapiGuidStruct),
        ("pid", ctypes.c_uint32),
    ]

