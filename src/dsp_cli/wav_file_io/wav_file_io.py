"""WAV reading and writing for the offline node CLI runner."""

import wave
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli.audio_clip import AudioClip
from src.dsp_cli.cli_constants import CliConstants
from src.dsp_cli.enums import BitDepth
from src.dsp_core import ServiceResult, StatusCode


class WavFileIo:
    """WAV reading and writing of the offline node runner."""

    @staticmethod
    def s_Read(path: Path) -> ServiceResult[AudioClip]:
        """Return ServiceResult[AudioClip] with float32 channels in [-1, 1]."""
        try:
            try:
                rate, data = wavfile.read(str(path))
            except (OSError, ValueError, EOFError) as exc:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_WAV_UNREADABLE}: {path} ({exc})",
                    code=StatusCode.ERROR,
                )
            norm = WavFileIo.c_ToFloat32(data)
            if norm is None:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_WAV_UNSUPPORTED}: {data.dtype}",
                    code=StatusCode.ERROR,
                )
            if norm.ndim == 1:
                norm = norm.reshape(-1, 1)
            channels = [
                np.ascontiguousarray(norm[:, i], dtype=np.float32)
                for i in range(norm.shape[1])
            ]
            return ServiceResult.s_Ok(AudioClip(sample_rate=rate, channels=channels))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_ToFloat32(data: np.ndarray) -> np.ndarray | None:
        """Normalize integer/float PCM arrays to float32, or None if unsupported."""
        try:
            if data.dtype == np.int16:
                return data.astype(np.float32) / CliConstants.PCM16_DIVISOR
            if data.dtype == np.int32:
                return (data.astype(np.float64) / CliConstants.PCM32_DIVISOR).astype(np.float32)
            if data.dtype == np.uint8:
                return (
                    data.astype(np.float32) - CliConstants.PCM8_OFFSET
                ) / CliConstants.PCM8_DIVISOR
            if data.dtype in (np.float32, np.float64):
                return data.astype(np.float32)
            return None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_Write(path: Path, clip: AudioClip, depth: BitDepth) -> ServiceResult[bool]:
        """Write clip at the requested bit depth."""
        try:
            stacked = np.stack(clip.m_channels, axis=1)
            try:
                if depth == BitDepth.FLOAT32:
                    wavfile.write(
                        str(path), clip.m_sample_rate, stacked.astype(np.float32)
                    )
                elif depth == BitDepth.PCM16:
                    scaled = np.round(np.clip(stacked, -1.0, 1.0) * CliConstants.PCM16_SCALE)
                    wavfile.write(str(path), clip.m_sample_rate, scaled.astype(np.int16))
                else:
                    WavFileIo.c_WritePcm24(path, clip.m_sample_rate, stacked)
            except (OSError, ValueError) as exc:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_WAV_WRITE}: {path} ({exc})",
                    code=StatusCode.ERROR,
                    data=False,
                )
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

    @staticmethod
    def c_WritePcm24(path: Path, rate: int, stacked: np.ndarray) -> bool:
        """Write packed little-endian 24-bit PCM through the standard wave module."""
        try:
            ints = np.round(np.clip(stacked, -1.0, 1.0) * CliConstants.PCM24_SCALE).astype(
                "<i4"
            )
            packed = (
                ints.reshape(-1)
                .view(np.uint8)
                .reshape(-1, 4)[:, : CliConstants.PCM24_BYTES]
            )
            with wave.open(str(path), "wb") as handle:
                handle.setnchannels(stacked.shape[1])
                handle.setsampwidth(CliConstants.PCM24_BYTES)
                handle.setframerate(rate)
                handle.writeframes(packed.tobytes())
            return True
        except Exception as exc:
            raise OSError(f"Failed to write PCM24 WAV {path}") from exc
        finally:
            pass

