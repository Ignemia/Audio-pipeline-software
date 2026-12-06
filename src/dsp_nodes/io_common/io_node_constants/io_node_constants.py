"""Shared bounds, defaults, and validation error messages for I/O nodes."""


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

