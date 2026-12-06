"""Compressor detector mode and preset identifier enumerations."""

from enum import Enum


class CompressorDetectMode(Enum):
    """Downward sidechain level detector topology for CompressorNode."""

    RMS = "RMS"
    PEAK = "Peak"

    @classmethod
    def try_from_str(cls, raw: object) -> "CompressorDetectMode | None":
        """Parse case-insensitive detector mode string into canonical enum member."""
        try:
            if not isinstance(raw, str):
                return None
            normalized = raw.strip().lower()
            if normalized == "rms":
                return cls.RMS
            if normalized == "peak":
                return cls.PEAK
            return None
        except Exception:
            return None
        finally:
            pass


class CompressorPresetId(Enum):
    """Six calibrated vocal compressor preset IDs (compressor_and_limiter.md)."""

    BALANCED = "balanced"
    UNIFORM = "uniform"
    WHISPERS = "whispers"
    YELLS = "yells"
    BROADCAST = "broadcast"
    GENTLE = "gentle"

    @classmethod
    def try_from_str(cls, raw: object) -> "CompressorPresetId | None":
        """Parse case-insensitive preset identifier string."""
        try:
            if not isinstance(raw, str):
                return None
            normalized = raw.strip().lower()
            for member in cls:
                if member.value == normalized:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass

