"""Hardware sample-format normalization to mono float32."""

import numpy as np

from src.dsp_math.audio_format_adapter.enums import InputSampleType
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.resampler_constants import ResamplerConstants


class AudioFormatAdapter:
    """Converts hardware int16/int24/stereo audio into sanitized mono float32."""

    @staticmethod
    def s_SanitizeNonFinite(samples: np.ndarray) -> np.ndarray:
        """Replace any NaN or +/-Inf values with 0.0 and clamp within [-1.0, +1.0]."""
        try:
            if samples is None or samples.size == 0:
                return np.zeros(0, dtype=np.float32)
            cleaned = np.nan_to_num(
                samples.astype(np.float32, copy=False),
                nan=DspConstants.ZERO,
                posinf=ResamplerConstants.MAX_CLIP,
                neginf=ResamplerConstants.MIN_CLIP,
            )
            return np.clip(
                cleaned,
                ResamplerConstants.MIN_CLIP,
                ResamplerConstants.MAX_CLIP,
            ).astype(np.float32, copy=False)
        except Exception as exc:
            raise RuntimeError("AudioFormatAdapter.s_SanitizeNonFinite failed") from exc
        finally:
            pass

    @staticmethod
    def c_DownmixToMono(samples: np.ndarray) -> np.ndarray:
        """Downmix multi-channel (N, C) audio to 1D mono float32 by channel averaging."""
        try:
            if samples is None or samples.size == 0:
                return np.zeros(0, dtype=np.float32)
            if samples.ndim == 1:
                return samples.astype(np.float32, copy=False)
            if samples.shape[1] == 1:
                return samples[:, 0].astype(np.float32, copy=False)
            return np.mean(samples, axis=1, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("AudioFormatAdapter.c_DownmixToMono failed") from exc
        finally:
            pass

    @staticmethod
    def s_Int24BytesToFloat32(raw_bytes: bytes) -> np.ndarray:
        """Decode packed little-endian 24-bit signed PCM bytes into mono float32."""
        try:
            if not raw_bytes:
                return np.zeros(0, dtype=np.float32)
            stride = ResamplerConstants.INT24_BYTES_PER_SAMPLE
            sample_count = len(raw_bytes) // stride
            if sample_count == 0:
                return np.zeros(0, dtype=np.float32)
            byte_arr = np.frombuffer(
                raw_bytes[: sample_count * stride],
                dtype=np.uint8,
            ).reshape(sample_count, stride)
            raw_i32 = (
                byte_arr[:, 0].astype(np.int32)
                | (byte_arr[:, 1].astype(np.int32) << 8)
                | (byte_arr[:, 2].astype(np.int32) << 16)
            )
            signed = np.where(
                (raw_i32 & ResamplerConstants.INT24_SIGN_BIT) != 0,
                raw_i32 - ResamplerConstants.INT24_SIGN_EXTEND,
                raw_i32,
            )
            scaled = signed.astype(np.float32) / ResamplerConstants.INT24_SCALE
            return AudioFormatAdapter.s_SanitizeNonFinite(scaled)
        except Exception as exc:
            raise RuntimeError("AudioFormatAdapter.s_Int24BytesToFloat32 failed") from exc
        finally:
            pass

    @staticmethod
    def s_ToFloat32Mono(
        raw_samples: np.ndarray,
        sample_type: InputSampleType = InputSampleType.FLOAT32,
    ) -> np.ndarray:
        """Convert integer or float multi-channel buffer into sanitized mono float32."""
        try:
            if raw_samples is None or raw_samples.size == 0:
                return np.zeros(0, dtype=np.float32)
            if sample_type == InputSampleType.INT16:
                converted = raw_samples.astype(np.float32) / ResamplerConstants.INT16_SCALE
            elif sample_type == InputSampleType.INT24:
                converted = raw_samples.astype(np.float32) / ResamplerConstants.INT24_SCALE
            else:
                converted = raw_samples.astype(np.float32, copy=False)
            mono = AudioFormatAdapter.c_DownmixToMono(converted)
            return AudioFormatAdapter.s_SanitizeNonFinite(mono)
        except Exception as exc:
            raise RuntimeError("AudioFormatAdapter.s_ToFloat32Mono failed") from exc
        finally:
            pass
