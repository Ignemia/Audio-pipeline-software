"""Hardware sample-format normalization to mono float32."""

import numpy as np

from src.dsp_math.audio_format_adapter.enums import InputSampleType
from src.dsp_math.resampler_constants import ResamplerConstants
from src.dsp_math.sample_sanitizer import SampleSanitizer


class AudioFormatAdapter:
    """Converts between PCM and float32, and hardware audio into sanitized mono float32."""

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
    def s_DownmixInto(samples: np.ndarray, mono: np.ndarray) -> int:
        """Average the channels of (N, C) float32 audio into mono without allocating; returns N."""
        try:
            frames, channels = samples.shape
            out = mono[:frames]
            # np.mean divides in float64 and takes a buffer for that; the result is the same.
            np.add.reduce(samples, axis=1, dtype=np.float32, out=out)
            np.divide(out, np.float32(channels), out=out)
            return frames
        except Exception as exc:
            raise RuntimeError("AudioFormatAdapter.s_DownmixInto failed") from exc
        finally:
            pass

    @staticmethod
    def s_PcmToFloat32(data: np.ndarray) -> np.ndarray:
        """Return float32 samples in [-1, 1] from int16, int32 or uint8 PCM, or from floats.

        Keeps the shape; raises ValueError for any other sample type.
        """
        try:
            if data.dtype == np.int16:
                return data.astype(np.float32) / ResamplerConstants.INT16_SCALE
            if data.dtype == np.int32:
                wide = data.astype(np.float64) / ResamplerConstants.INT32_SCALE
                return wide.astype(np.float32)
            if data.dtype == np.uint8:
                centered = data.astype(np.float32) - ResamplerConstants.UINT8_SCALE
                return centered / ResamplerConstants.UINT8_SCALE
            if data.dtype in (np.float32, np.float64):
                return data.astype(np.float32)
            raise ValueError(f"Unsupported PCM sample type: {data.dtype}")
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError("AudioFormatAdapter.s_PcmToFloat32 failed") from exc
        finally:
            pass

    @staticmethod
    def s_Float32ToPcm(samples: np.ndarray, sample_type: InputSampleType) -> np.ndarray:
        """Round to int16, or to 24-bit values held in int32, with the scale used for reading.

        Samples read from PCM come back unchanged; +1.0 and above give the largest value.
        """
        try:
            if sample_type == InputSampleType.INT16:
                scale, pcm_type = ResamplerConstants.INT16_SCALE, "<i2"
                highest = ResamplerConstants.INT16_MAX_SCALE
            elif sample_type == InputSampleType.INT24:
                scale, pcm_type = ResamplerConstants.INT24_SCALE, "<i4"
                highest = ResamplerConstants.INT24_MAX_SCALE
            else:
                raise ValueError(f"Not a PCM sample type: {sample_type}")
            clipped = np.clip(samples, ResamplerConstants.MIN_CLIP, ResamplerConstants.MAX_CLIP)
            return np.minimum(np.rint(clipped * scale), highest).astype(pcm_type)
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError("AudioFormatAdapter.s_Float32ToPcm failed") from exc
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
            return SampleSanitizer.s_SanitizeNonFinite(scaled)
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
            return SampleSanitizer.s_SanitizeNonFinite(mono)
        except Exception as exc:
            raise RuntimeError("AudioFormatAdapter.s_ToFloat32Mono failed") from exc
        finally:
            pass
