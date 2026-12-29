"""Numerical epsilons, smoothing bounds, STFT geometry, and validation messages."""

from src.dsp_core import DspBaseConstants


class DspPrimitiveConstants:
    """Limits and messages shared by the DSP math classes."""

    EPSILON: float = 1e-12
    DEFAULT_FLOOR_DB: float = DspBaseConstants.SILENCE_DBFS
    MIN_SMOOTH_MS: float = 0.0
    MAX_SMOOTH_MS: float = 50.0
    DEFAULT_SMOOTH_MS: float = 5.0
    SNAP_EPSILON: float = 1e-7
    GLIDE_STAGES: int = 4  # one-pole smoothers in a row in a SoftStartGlide
    # That many time constants of one of them until a step has arrived by 63 % (1 - 1/e).
    GLIDE_STAGE_TIMES: float = 4.352
    COLA_DEFAULT_SCALE: float = 0.5
    DEFAULT_STFT_SIZE: int = 512
    DEFAULT_STFT_HOP: int = 128
    MIN_STFT_SIZE: int = 64
    DC_BLOCK_DEFAULT_HZ: float = 5.0
    MIN_DC_HZ: float = 1.0
    MAX_DC_HZ: float = 40.0
    DEFAULT_DELAY_BLOCK_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    DEFAULT_FRAMER_CAPACITY: int = 2048
    MIN_FRAMER_CAPACITY: int = 512
    MIN_HOP_SIZE: int = 16
    FRAMER_MIN_HOPS: int = 4  # a hop framer holds at least this many hops
    MSG_INVALID_FLOAT: str = "This value is not a number, too low or too high"
    MSG_INVALID_BOOL: str = "This can only be on or off (true or false)"
    MSG_INVALID_PARAM_BOOL: str = "'{name}' can only be on or off (true or false)"
    MSG_INVALID_CHOICE: str = "This is none of the possible choices"
