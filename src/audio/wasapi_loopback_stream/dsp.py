"""PCM decoding and surround downmix utilities for WASAPI loopback streams."""

import numpy as np

from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_math import LevelMeter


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
            arr = (
                np.frombuffer(raw, dtype="<i2", count=frames * channels).astype(np.float32)
                * WasapiLoopbackConstants.SCALE_INT16
            )
        elif bits_per_sample == WasapiLoopbackConstants.BITS_24:
            byte_count = frames * channels * WasapiLoopbackConstants.BYTES_PER_INT24
            packed_bytes = np.frombuffer(raw, dtype=np.uint8, count=byte_count).reshape(
                -1, WasapiLoopbackConstants.BYTES_PER_INT24
            )
            signed = (
                packed_bytes[:, 0].astype(np.int32)
                | (packed_bytes[:, 1].astype(np.int32) << 8)
                | (packed_bytes[:, 2].astype(np.int8).astype(np.int32) << 16)
            )
            arr = signed.astype(np.float32) * WasapiLoopbackConstants.SCALE_INT24
        elif bits_per_sample == WasapiLoopbackConstants.BITS_32 and not is_float:
            arr = (
                np.frombuffer(raw, dtype="<i4", count=frames * channels).astype(np.float32)
                * WasapiLoopbackConstants.SCALE_INT32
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
                WasapiLoopbackConstants.MIN_DOWNMIX_CLIP,
                WasapiLoopbackConstants.MAX_DOWNMIX_CLIP,
            ).astype(np.float32, copy=False)

        ch_rms = LevelMeter.s_RmsPerChannel(shaped)
        active_cnt = max(
            WasapiLoopbackConstants.MIN_ACTIVE_CHANNELS,
            int(np.count_nonzero(ch_rms > WasapiLoopbackConstants.CHANNEL_ACTIVE_RMS)),
        )
        return np.clip(
            np.sum(shaped, axis=1, dtype=np.float32) / np.float32(active_cnt),
            WasapiLoopbackConstants.MIN_DOWNMIX_CLIP,
            WasapiLoopbackConstants.MAX_DOWNMIX_CLIP,
        ).astype(np.float32, copy=False)
    except Exception:
        return np.zeros(max(0, frames), dtype=np.float32)
    finally:
        pass

