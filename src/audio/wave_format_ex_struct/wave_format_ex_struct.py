"""Packed WinMM WAVEFORMATEX ctypes binary structure."""

import ctypes


class WaveFormatExStruct(ctypes.Structure):
    """Packed WAVEFORMATEX matching WinMM binary layout."""

    _pack_ = 2
    _fields_ = [
        ("wFormatTag", ctypes.c_uint16),
        ("nChannels", ctypes.c_uint16),
        ("nSamplesPerSec", ctypes.c_uint32),
        ("nAvgBytesPerSec", ctypes.c_uint32),
        ("nBlockAlign", ctypes.c_uint16),
        ("wBitsPerSample", ctypes.c_uint16),
        ("cbSize", ctypes.c_uint16),
    ]

