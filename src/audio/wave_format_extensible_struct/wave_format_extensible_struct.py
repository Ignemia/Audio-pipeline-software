"""Packed WinMM WAVEFORMATEXTENSIBLE ctypes structure exposing SubFormat GUID."""

import ctypes

from src.audio.wave_format_ex_struct import WaveFormatExStruct
from src.win32 import GuidStruct


class WaveFormatExtensibleStruct(ctypes.Structure):
    """Packed WAVEFORMATEXTENSIBLE exposing exact ValidBits and SubFormat GUID."""

    _pack_ = 2
    _fields_ = [
        ("Format", WaveFormatExStruct),
        ("wValidBitsPerSample", ctypes.c_uint16),
        ("dwChannelMask", ctypes.c_uint32),
        ("SubFormat", GuidStruct),
    ]

