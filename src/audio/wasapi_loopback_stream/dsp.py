"""PCM decoding and surround downmix utilities for WASAPI loopback streams."""

import numpy as np

from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_math import AudioFormatAdapter, LevelMeter, ResamplerConstants


def Audio_Decode_Loopback_Bytes(
    raw: bytes,
    frames: int,
    channels: int,
    bits_per_sample: int,
    is_float: bool,
) -> np.ndarray:
    """Decode raw interleaved float32 or PCM 16/24/32 bytes into normalized mono float32."""
    try:
        if frames <= 0 or channels <= 0 or not raw:
            return np.zeros(0, dtype=np.float32)

        if is_float and bits_per_sample == WasapiLoopbackConstants.BITS_32:
            arr = np.frombuffer(raw, dtype="<f4", count=frames * channels).astype(np.float32)
        elif bits_per_sample == WasapiLoopbackConstants.BITS_16:
            arr = AudioFormatAdapter.s_PcmToFloat32(
                np.frombuffer(raw, dtype="<i2", count=frames * channels)
            )
        elif bits_per_sample == WasapiLoopbackConstants.BITS_24:
            byte_count = frames * channels * WasapiLoopbackConstants.BYTES_PER_INT24
            packed_bytes = np.frombuffer(raw, dtype=np.uint8, count=byte_count).tobytes()
            arr = AudioFormatAdapter.s_Int24BytesToFloat32(packed_bytes)
        elif bits_per_sample == WasapiLoopbackConstants.BITS_32 and not is_float:
            arr = AudioFormatAdapter.s_PcmToFloat32(
                np.frombuffer(raw, dtype="<i4", count=frames * channels)
            )
        else:
            return np.zeros(frames, dtype=np.float32)

        if channels == WasapiLoopbackConstants.MONO_CHANNELS:
            return arr
        shaped = arr.reshape(frames, channels)
        if channels == WasapiLoopbackConstants.STEREO_CHANNELS:
            return (WasapiLoopbackConstants.STEREO_HALF * (shaped[:, 0] + shaped[:, 1])).astype(
                np.float32, copy=False
            )
        surround_weights = WasapiLoopbackConstants.SURROUND_DOWNMIX_WEIGHTS.get(channels)
        if surround_weights is not None:
            weights = np.asarray(surround_weights, dtype=np.float32)
            return np.clip(
                shaped @ weights,
                ResamplerConstants.MIN_CLIP,
                ResamplerConstants.MAX_CLIP,
            ).astype(np.float32, copy=False)

        ch_rms = LevelMeter.s_RmsPerChannel(shaped)
        active_cnt = max(
            WasapiLoopbackConstants.MIN_ACTIVE_CHANNELS,
            int(np.count_nonzero(ch_rms > WasapiLoopbackConstants.CHANNEL_ACTIVE_RMS)),
        )
        return np.clip(
            np.sum(shaped, axis=1, dtype=np.float32) / np.float32(active_cnt),
            ResamplerConstants.MIN_CLIP,
            ResamplerConstants.MAX_CLIP,
        ).astype(np.float32, copy=False)
    except Exception:
        return np.zeros(max(0, frames), dtype=np.float32)
    finally:
        pass

