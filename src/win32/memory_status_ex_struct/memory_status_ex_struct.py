"""Windows MEMORYSTATUSEX: how much memory the computer has and how much is free."""

import ctypes


class MemoryStatusExStruct(ctypes.Structure):
    """MEMORYSTATUSEX layout; Length holds the size of the structure before the call."""

    _fields_ = [
        ("Length", ctypes.c_uint32),
        ("MemoryLoad", ctypes.c_uint32),
        ("TotalPhys", ctypes.c_uint64),
        ("AvailPhys", ctypes.c_uint64),
        ("TotalPageFile", ctypes.c_uint64),
        ("AvailPageFile", ctypes.c_uint64),
        ("TotalVirtual", ctypes.c_uint64),
        ("AvailVirtual", ctypes.c_uint64),
        ("AvailExtendedVirtual", ctypes.c_uint64),
    ]
