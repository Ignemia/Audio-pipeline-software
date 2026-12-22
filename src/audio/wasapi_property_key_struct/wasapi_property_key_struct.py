"""Windows PROPERTYKEY ctypes structure definition."""

import ctypes

from src.win32 import GuidStruct


class WasapiPropertyKeyStruct(ctypes.Structure):
    """Windows PROPERTYKEY struct (GUID fmtid + DWORD pid)."""

    _fields_ = [
        ("fmtid", GuidStruct),
        ("pid", ctypes.c_uint32),
    ]

