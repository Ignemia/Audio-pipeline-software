"""Input sample types and resampler constants."""


from enum import Enum



class InputSampleType(Enum):
    """Supported hardware PCM input sample formats."""

    FLOAT32 = "float32"
    INT16 = "int16"
    INT24 = "int24"


class ResamplerConstants:
    """Normalization divisors, clipping bounds, and polyphase FIR filter parameters."""

    INT16_SCALE: float = 32768.0
    INT24_SCALE: float = 8388608.0
    INT24_BYTES_PER_SAMPLE: int = 3
    INT24_SIGN_BIT: int = 0x800000
    INT24_SIGN_EXTEND: int = 0x1000000
    MIN_CLIP: float = -1.0
    MAX_CLIP: float = 1.0
    FIR_HALF_LEN: int = 16
    KAISER_BETA: float = 5.0
    NYQUIST_GUARD: float = 0.96
    MSG_INVALID_RATE: str = "Sample rate out of valid range"
    MSG_CONFIGURED: str = "Streaming resampler configured"
