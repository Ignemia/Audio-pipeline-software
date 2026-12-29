"""Gain, polarity and title constants for passthrough placeholder nodes."""

from src.dsp_core import DspBaseConstants


class PassthroughConstants:
    """Gain bounds, titles and messages."""

    ANC_INPUT_TITLE: str = "ANC Mic Input"
    ANC_FILTER_TITLE: str = "ANC Filter"
    MIN_GAIN_DB: float = -48.0
    MAX_GAIN_DB: float = 48.0
    MSG_INVALID_GAIN: str = (
        f"Gain/trim parameter must be a finite number in [{MIN_GAIN_DB}, {MAX_GAIN_DB}] dB"
    )
    DEFAULT_SMOOTH_MS: float = 0.0
    INITIAL_SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    MSG_INVALID_SMOOTH: str = "Smoothing is fixed at 0 ms for passthrough nodes"

