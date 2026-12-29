"""Windows D3DKMT_OPENADAPTERFROMLUID: open an adapter by its local id."""

import ctypes


class D3dkmtOpenAdapterStruct(ctypes.Structure):
    """D3DKMT_OPENADAPTERFROMLUID layout."""

    _fields_ = [
        ("LuidLow", ctypes.c_uint),
        ("LuidHigh", ctypes.c_long),
        ("Handle", ctypes.c_uint),
    ]
