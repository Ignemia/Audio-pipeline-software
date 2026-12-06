"""Canonical parameter and alias keys for MicInputNode and VirtualOutputNode."""

from typing import ClassVar


class IoNodeParamKeys:
    """Canonical parameter and alias keys matching mockup JSON state."""

    DEV: str = "dev"
    TRIM: str = "trim"
    GAIN: str = "gain"
    GAIN_LEGACY: str = "gain_db"
    DC_BLOCK: str = "dcBlock"
    PHASE_INVERT: str = "phaseInvert"
    GAIN_SMOOTH_MS: str = "gainSmoothMs"
    DEST: str = "dest"
    OUTPUT_CAP: str = "outputCap"
    INPUT_GAIN_ALIASES: ClassVar[tuple[str, ...]] = (TRIM, GAIN, GAIN_LEGACY)
    OUTPUT_GAIN_ALIASES: ClassVar[tuple[str, ...]] = (GAIN, TRIM, GAIN_LEGACY)

