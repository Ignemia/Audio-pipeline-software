"""Windows D3DKMT_QUERYADAPTERINFO: ask the graphics kernel about an adapter."""

import ctypes


class D3dkmtQueryAdapterStruct(ctypes.Structure):
    """D3DKMT_QUERYADAPTERINFO layout."""

    _fields_ = [
        ("Handle", ctypes.c_uint),
        ("Type", ctypes.c_int),
        ("Data", ctypes.c_void_p),
        ("Size", ctypes.c_uint),
    ]
