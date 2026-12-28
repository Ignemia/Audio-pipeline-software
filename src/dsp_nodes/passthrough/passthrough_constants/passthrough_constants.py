"""Gain, output-cap, and polarity constants for passthrough placeholder nodes."""

from src.dsp_core import DspBaseConstants
from src.dsp_output_controls import LevelStageConstants


class PassthroughConstants:
    """Gain, output-cap, and polarity parameter names, bounds, and messages."""

    PARAM_GAIN_DB: str = "trim"
    PARAM_GAIN_ALT: str = "gain"
    PARAM_GAIN_LEGACY: str = "gain_db"
    PARAM_OUTPUT_CAP_DB: str = "outputCap"
    PARAM_PHASE_INVERT: str = "phaseInvert"
    MIN_GAIN_DB: float = -48.0
    MAX_GAIN_DB: float = 48.0
    MSG_INVALID_GAIN: str = (
        f"Gain/trim parameter must be a finite number in [{MIN_GAIN_DB}, {MAX_GAIN_DB}] dB"
    )
    MSG_INVALID_OUTPUT_CAP: str = (
        "Output volume cap must be a finite number in "
        f"[{LevelStageConstants.MIN_CAP_DB}, {LevelStageConstants.MAX_CAP_DB}] dBFS"
    )
    DEFAULT_SMOOTH_MS: float = 0.0
    INITIAL_SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    MSG_INVALID_SMOOTH: str = "Smoothing is fixed at 0 ms for passthrough nodes"
    MSG_INVALID_BOOL: str = "Boolean flag expected"

