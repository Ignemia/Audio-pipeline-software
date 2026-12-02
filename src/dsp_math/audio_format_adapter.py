"""Hardware sample-format normalization to mono float32."""


import numpy as np

from src.dsp_math.constants import DspConstants
from src.dsp_math.resampler_constants import InputSampleType
from src.dsp_math.resampler_constants import ResamplerConstants


class AudioFormatAdapter:
    """Converts hardware int16/int24/stereo audio into sanitized mono float32 [-1.0, +1.0]."""

    @classmethod
    def sanitize_non_finite(cls, samples: np.ndarray) -> np.ndarray:
        """Replace any NaN or +/-Inf values with 0.0 and clamp within [-1.0, +1.0]."""
        cleaned = np.nan_to_num(
            samples.astype(np.float32, copy=False),
            nan=DspConstants.ZERO,
            posinf=ResamplerConstants.MAX_CLIP,
            neginf=ResamplerConstants.MIN_CLIP,
        )
        return np.clip(cleaned, ResamplerConstants.MIN_CLIP, ResamplerConstants.MAX_CLIP).astype(
            np.float32, copy=False
        )

    @classmethod
    def downmix_to_mono(cls, samples: np.ndarray) -> np.ndarray:
        """Downmix multi-channel (N, C) audio to 1D mono float32 by channel averaging."""
        if samples.ndim == 1:
            return samples.astype(np.float32, copy=False)
        if samples.shape[1] == 1:
            return samples[:, 0].astype(np.float32, copy=False)
        return np.mean(samples, axis=1, dtype=np.float32)

    @classmethod
    def int24_bytes_to_float32(cls, raw_bytes: bytes) -> np.ndarray:
        """Decode packed little-endian 24-bit signed PCM bytes into mono float32 [-1.0, +1.0]."""
        stride = ResamplerConstants.INT24_BYTES_PER_SAMPLE
        sample_count = len(raw_bytes) // stride
        if sample_count == 0:
            return np.zeros(0, dtype=np.float32)

        byte_arr = np.frombuffer(raw_bytes[: sample_count * stride], dtype=np.uint8).reshape(
            sample_count, stride
        )
        raw_i32 = (
            byte_arr[:, 0].astype(np.int32)
            | (byte_arr[:, 1].astype(np.int32) << 8)
            | (byte_arr[:, 2].astype(np.int32) << 16)
        )
        # Sign-extend negative 24-bit integers
        signed = np.where(
            (raw_i32 & ResamplerConstants.INT24_SIGN_BIT) != 0,
            raw_i32 - ResamplerConstants.INT24_SIGN_EXTEND,
            raw_i32,
        )
        scaled = signed.astype(np.float32) / ResamplerConstants.INT24_SCALE
        return cls.sanitize_non_finite(scaled)

    @classmethod
    def to_float32_mono(
        cls,
        raw_samples: np.ndarray,
        sample_type: InputSampleType = InputSampleType.FLOAT32,
    ) -> np.ndarray:
        """Convert integer or float multi-channel buffer into sanitized mono float32."""
        if sample_type == InputSampleType.INT16:
            converted = raw_samples.astype(np.float32) / ResamplerConstants.INT16_SCALE
        elif sample_type == InputSampleType.INT24:
            converted = raw_samples.astype(np.float32) / ResamplerConstants.INT24_SCALE
        else:
            converted = raw_samples.astype(np.float32, copy=False)

        mono = cls.downmix_to_mono(converted)
        return cls.sanitize_non_finite(mono)
