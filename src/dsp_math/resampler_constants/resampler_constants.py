"""Normalization divisors, clipping bounds, and polyphase FIR filter parameters."""


class ResamplerConstants:
    """Values the resamplers share."""

    # Reading divides by the size of the negative range; writing multiplies by the positive
    # maximum, so that +1.0 does not wrap around.
    INT16_SCALE: float = 32768.0
    INT16_MAX_SCALE: float = 32767.0
    INT24_SCALE: float = 8388608.0
    INT24_MAX_SCALE: float = 8388607.0
    INT32_SCALE: float = 2147483648.0
    UINT8_SCALE: float = 128.0  # also the value of silence in 8-bit WAV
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
