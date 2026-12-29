"""Decoding of captured speaker bytes for WASAPI loopback streams."""

import numpy as np

from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_mix_format import WasapiMixFormat
from src.dsp_math import AudioFormatAdapter, SurroundDownmixer


def Audio_Decode_Loopback_Bytes(
    raw: bytes,
    frames: int,
    mix_format: WasapiMixFormat,
) -> np.ndarray:
    """Decode raw interleaved float32 or PCM 16/24/32 bytes into normalized mono float32."""
    try:
        channels = mix_format.m_channels
        bits_per_sample = mix_format.m_bits_per_sample
        is_float = mix_format.m_is_float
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
            raise ValueError(f"Unsupported sample format: {bits_per_sample} bits")

        return SurroundDownmixer.s_ToMono(arr.reshape(frames, channels))
    except Exception as exc:  # the caller marks the packet as failed; it is not silence
        raise RuntimeError(f"Speaker sound cannot be decoded: {exc}") from exc
    finally:
        pass

