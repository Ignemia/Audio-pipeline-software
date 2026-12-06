"""WAV reading and writing for the offline node CLI runner."""

import wave
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli.constants import BitDepth, CliConstants
from src.dsp_cli.models import AudioClip
from src.dsp_core import ServiceResult, StatusCode


class WavFileIo:
    """Only module that touches the WAV file format."""

    @classmethod
    def read(cls, path: Path) -> ServiceResult:
        """Return ServiceResult[AudioClip] with float32 channels in [-1, 1]."""
        try:
            rate, data = wavfile.read(str(path))
        except (OSError, ValueError, EOFError) as exc:
            return ServiceResult.s_Err(
                f"{CliConstants.MSG_WAV_UNREADABLE}: {path} ({exc})", code=StatusCode.ERROR
            )
        norm = cls._to_float32(data)
        if norm is None:
            return ServiceResult.s_Err(
                f"{CliConstants.MSG_WAV_UNSUPPORTED}: {data.dtype}", code=StatusCode.ERROR
            )
        if norm.ndim == 1:
            norm = norm.reshape(-1, 1)
        channels = [
            np.ascontiguousarray(norm[:, i], dtype=np.float32) for i in range(norm.shape[1])
        ]
        return ServiceResult.s_Ok(AudioClip(sample_rate=rate, channels=channels))

    @classmethod
    def _to_float32(cls, data: np.ndarray) -> np.ndarray | None:
        """Normalize integer/float PCM arrays to float32, or None for unsupported dtypes."""
        if data.dtype == np.int16:
            return data.astype(np.float32) / CliConstants.PCM16_DIVISOR
        if data.dtype == np.int32:
            return (data.astype(np.float64) / CliConstants.PCM32_DIVISOR).astype(np.float32)
        if data.dtype == np.uint8:
            return (data.astype(np.float32) - CliConstants.PCM8_OFFSET) / CliConstants.PCM8_DIVISOR
        if data.dtype in (np.float32, np.float64):
            return data.astype(np.float32)
        return None

    @classmethod
    def write(cls, path: Path, clip: AudioClip, depth: BitDepth) -> ServiceResult:
        """Write clip at the requested bit depth."""
        stacked = np.stack(clip.channels, axis=1)
        try:
            if depth == BitDepth.FLOAT32:
                wavfile.write(str(path), clip.sample_rate, stacked.astype(np.float32))
            elif depth == BitDepth.PCM16:
                scaled = np.round(np.clip(stacked, -1.0, 1.0) * CliConstants.PCM16_SCALE)
                wavfile.write(str(path), clip.sample_rate, scaled.astype(np.int16))
            else:
                cls._write_pcm24(path, clip.sample_rate, stacked)
        except (OSError, ValueError) as exc:
            return ServiceResult.s_Err(
                f"{CliConstants.MSG_WAV_WRITE}: {path} ({exc})", code=StatusCode.ERROR
            )
        return ServiceResult.s_Ok(True)

    @classmethod
    def _write_pcm24(cls, path: Path, rate: int, stacked: np.ndarray) -> bool:
        """Write packed little-endian 24-bit PCM through the standard wave module."""
        ints = np.round(np.clip(stacked, -1.0, 1.0) * CliConstants.PCM24_SCALE).astype("<i4")
        packed = ints.reshape(-1).view(np.uint8).reshape(-1, 4)[:, : CliConstants.PCM24_BYTES]
        with wave.open(str(path), "wb") as handle:
            handle.setnchannels(stacked.shape[1])
            handle.setsampwidth(CliConstants.PCM24_BYTES)
            handle.setframerate(rate)
            handle.writeframes(packed.tobytes())
        return True
