"""Shared bounds, defaults, and validation error messages for I/O nodes."""

from src.dsp_core import AudioNodeConstants, DspBaseConstants
from src.dsp_output_controls import LevelStageConstants


class IoNodeConstants:
    """Bounds, defaults, and validation error strings for MicInputNode and VirtualOutputNode."""

    DEFAULT_INPUT_NAME: str = AudioNodeConstants.INPUT_NODE_NAME
    DEFAULT_OUTPUT_NAME: str = "Virtual Output"
    MIN_GAIN_DB: float = -24.0
    MAX_GAIN_DB: float = 24.0
    MIN_SMOOTH_MS: float = 0.0
    MAX_SMOOTH_MS: float = 30.0
    DEFAULT_SMOOTH_MS: float = 5.0
    DC_CUTOFF_HZ: float = 5.0
    INITIAL_SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    DEFAULT_INPUT_DEV: str = ""
    MSG_DC_RESUME_FAILED: str = "The DC blocker could not be started again"
    MSG_INVALID_GAIN: str = f"The gain must be between {MIN_GAIN_DB:g} and {MAX_GAIN_DB:g} dB"
    MSG_INVALID_CAP: str = (
        f"The output volume cap must be between {LevelStageConstants.MIN_CAP_DB:g} and "
        f"{LevelStageConstants.MAX_CAP_DB:g} dBFS"
    )
    MSG_INVALID_SMOOTH: str = (
        f"The gain smoothing time must be between {MIN_SMOOTH_MS:g} and {MAX_SMOOTH_MS:g} ms"
    )

