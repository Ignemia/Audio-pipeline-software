"""64-bit-safe Windows PROPVARIANT ctypes structure definition."""

import ctypes


class WasapiPropVariantStruct(ctypes.Structure):
    """64-bit-safe Windows PROPVARIANT holding VT_LPWSTR pointer cleanly."""

    _fields_ = [
        ("vt", ctypes.c_uint16),
        ("wReserved1", ctypes.c_uint16),
        ("wReserved2", ctypes.c_uint16),
        ("wReserved3", ctypes.c_uint16),
        ("ptrVal", ctypes.c_void_p),
        ("pad2", ctypes.c_uint64),
    ]

