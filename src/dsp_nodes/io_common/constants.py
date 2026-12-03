"""Shared constants, parameter keys, telemetry keys, and presets for Mic Input and Virtual Output
nodes.
"""

from typing import ClassVar


class IoNodeConstants:
    """Bounds, defaults, and validation error strings for MicInputNode and VirtualOutputNode."""

    MIN_GAIN_DB: float = -24.0
    MAX_GAIN_DB: float = 24.0
    MIN_SMOOTH_MS: float = 0.0
    MAX_SMOOTH_MS: float = 30.0
    DEFAULT_SMOOTH_MS: float = 5.0
    DC_CUTOFF_HZ: float = 5.0
    INITIAL_SCRATCH_CAPACITY: int = 1024
    DEFAULT_INPUT_DEV: str = "Shure MV7"
    DEFAULT_OUTPUT_DEST: str = "VB-Cable In"
    MSG_INVALID_GAIN: str = "Gain/trim must be a finite number in [-24.0, +24.0] dB"
    MSG_INVALID_CAP: str = "Output cap ceiling must be a finite number in [-36.0, 0.0] dBFS"
    MSG_INVALID_SMOOTH: str = "Smoothing duration must be a finite number in [0.0, 30.0] ms"
    MSG_INVALID_BOOL: str = "Boolean parameter expected"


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


class IoNodeTelemetryKeys:
    """Canonical telemetry custom_metrics keys published by I/O nodes."""

    TRIM_DB: str = "trim_db"
    DC_BLOCK: str = "dc_block"
    PHASE_INVERT: str = "phase_invert"
    GAIN_SMOOTH_MS: str = "gain_smooth_ms"
    DC_OFFSET_EST: str = "dc_offset_est"
    GAIN_DB: str = "gain_db"
    OUTPUT_CAP_DBFS: str = "output_cap_dbfs"
    CLIPPED_SAMPLES: str = "clipped_samples"
    IS_CLIPPING: str = "is_clipping"
    CAP_ENGAGED: str = "cap_engaged"
    HEADROOM_DB: str = "headroom_db"


class IoPresetCatalog:
    """Pre-defined presets matching UI preset chips for Mic Input and Virtual Output."""

    INPUT_PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        "close": {
            IoNodeParamKeys.TRIM: 0.0,
            IoNodeParamKeys.DC_BLOCK: True,
            IoNodeParamKeys.PHASE_INVERT: False,
        },
        "far": {
            IoNodeParamKeys.TRIM: 5.0,
            IoNodeParamKeys.DC_BLOCK: True,
            IoNodeParamKeys.PHASE_INVERT: False,
        },
    }
    OUTPUT_PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        "standard": {IoNodeParamKeys.GAIN: 0.0, IoNodeParamKeys.OUTPUT_CAP: 0.0},
        "boost": {IoNodeParamKeys.GAIN: 2.0, IoNodeParamKeys.OUTPUT_CAP: -0.5},
    }
