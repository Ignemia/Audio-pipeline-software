"""Gain, polarity and title constants for passthrough placeholder nodes."""

from src.dsp_core import DspBaseConstants


class PassthroughConstants:
    """Gain bounds, titles and messages."""

    ANC_INPUT_TITLE: str = "ANC Mic Input"
    ANC_FILTER_TITLE: str = "ANC Filter"
    MIN_GAIN_DB: float = -48.0
    MAX_GAIN_DB: float = 48.0
    MSG_INVALID_GAIN: str = f"The gain must be between {MIN_GAIN_DB:g} and {MAX_GAIN_DB:g} dB"
    DEFAULT_SMOOTH_MS: float = 0.0
    INITIAL_SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    MSG_INVALID_SMOOTH: str = "The gain smoothing time of this filter is always 0 ms"

