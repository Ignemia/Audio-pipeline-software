"""WAV reading and writing for the offline node CLI runner."""

import wave
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli.audio_clip import AudioClip
from src.dsp_cli.cli_constants import CliConstants
from src.dsp_cli.enums import BitDepth
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import AudioFormatAdapter, InputSampleType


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
            try:
                norm = AudioFormatAdapter.s_PcmToFloat32(data)
            except ValueError:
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
            return ServiceResult.s_Ok(AudioClip(m_sample_rate=rate, m_channels=channels))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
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
                    pcm = AudioFormatAdapter.s_Float32ToPcm(stacked, InputSampleType.INT16)
                    wavfile.write(str(path), clip.m_sample_rate, pcm)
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
            ints = AudioFormatAdapter.s_Float32ToPcm(stacked, InputSampleType.INT24)
            bytes_of_samples = ints.reshape(-1).view(np.uint8)
            per_sample = bytes_of_samples.reshape(-1, CliConstants.PCM32_BYTES)
            # Little-endian: the dropped fourth byte is the highest, which only repeats the sign.
            packed = per_sample[:, : CliConstants.PCM24_BYTES]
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

