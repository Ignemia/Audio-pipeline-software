"""Windows DXGI_ADAPTER_DESC1: the facts DXGI gives about one graphics adapter."""

import ctypes


class DxgiAdapterDescStruct(ctypes.Structure):
    """DXGI_ADAPTER_DESC1 layout."""

    _fields_ = [
        ("Description", ctypes.c_wchar * 128),
        ("VendorId", ctypes.c_uint),
        ("DeviceId", ctypes.c_uint),
        ("SubSysId", ctypes.c_uint),
        ("Revision", ctypes.c_uint),
        ("DedicatedVideoMemory", ctypes.c_size_t),
        ("DedicatedSystemMemory", ctypes.c_size_t),
        ("SharedSystemMemory", ctypes.c_size_t),
        ("LuidLow", ctypes.c_uint),
        ("LuidHigh", ctypes.c_long),
        ("Flags", ctypes.c_uint),
    ]
