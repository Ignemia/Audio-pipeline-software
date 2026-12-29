"""Compressor detector mode and preset identifier enumerations."""

from src.dsp_core import TextEnum


class CompressorDetectMode(TextEnum):
    """Downward sidechain level detector topology for CompressorNode."""

    RMS = "RMS"
    PEAK = "Peak"


class CompressorPresetId(TextEnum):
    """Six calibrated vocal compressor preset IDs (compressor_and_limiter.md)."""

    BALANCED = "balanced"
    UNIFORM = "uniform"
    WHISPERS = "whispers"
    YELLS = "yells"
    BROADCAST = "broadcast"
    GENTLE = "gentle"
