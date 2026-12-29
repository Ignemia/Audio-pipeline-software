"""Compressor preset identifiers."""

from src.dsp_core import TextEnum


class CompressorPresetId(TextEnum):
    """Six calibrated vocal compressor preset IDs (compressor_and_limiter.md)."""

    BALANCED = "balanced"
    UNIFORM = "uniform"
    WHISPERS = "whispers"
    YELLS = "yells"
    BROADCAST = "broadcast"
    GENTLE = "gentle"
