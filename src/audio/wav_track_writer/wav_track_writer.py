"""Streams synchronized mono 16-bit PCM WAV pairs strictly on the background writer thread."""

import contextlib
import wave
from pathlib import Path

import numpy as np

from src.audio.recorder_constants import RecorderConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult
from src.dsp_math import AudioFormatAdapter, InputSampleType


class WavTrackWriter:
    """Streams synchronized mono 16-bit PCM WAV pairs strictly on background writer thread."""

    def __init__(self) -> None:
        """Initialize empty file handle slots."""
        try:
            self.__m_raw_wav: wave.Wave_write | None = None
            self.__m_proc_wav: wave.Wave_write | None = None
            self.__m_frames_written: int = 0
            self.__m_failure: str = ""  # why this pair takes no more sound
        except Exception as exc:
            raise RuntimeError(f"Failed initializing WavTrackWriter: {exc}") from exc
        finally:
            pass

    def m_open_pair(
        self,
        raw_path: Path,
        proc_path: Path,
        sample_rate: int,
    ) -> ServiceResult[bool]:
        """Create and initialize headers for both Raw and Processed WAV files."""
        try:
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            raw_w = wave.open(str(raw_path), "wb")  # noqa: SIM115
            self.__m_raw_wav = raw_w  # held at once, so that a later failure can close it
            raw_w.setnchannels(RecorderConstants.WAV_CHANNELS)
            raw_w.setsampwidth(RecorderConstants.WAV_SAMPLE_WIDTH_BYTES)
            raw_w.setframerate(sample_rate)

            proc_w = wave.open(str(proc_path), "wb")  # noqa: SIM115
            self.__m_proc_wav = proc_w
            proc_w.setnchannels(RecorderConstants.WAV_CHANNELS)
            proc_w.setsampwidth(RecorderConstants.WAV_SAMPLE_WIDTH_BYTES)
            proc_w.setframerate(sample_rate)

            self.__m_frames_written = 0
            self.__m_failure = ""
            return ServiceResult.s_Ok(True, RecorderConstants.MSG_WAV_PAIR_OPENED)
        except OSError as exc:
            self.m_close_pair()
            for half_opened in (raw_path, proc_path):
                with contextlib.suppress(OSError):
                    half_opened.unlink(missing_ok=True)
            return LoggedFailure.s_Answer(
                RecorderConstants.MSG_WAV_OPEN_FAILED,
                exc,
                RuntimeEventCategory.RECORDING,
                data=False,
            )
        finally:
            pass

    @staticmethod
    def c_Float32ToPcm16Bytes(samples: np.ndarray) -> bytes:
        """Clamp float32 [-1.0, +1.0] samples and encode as signed int16 bytes."""
        try:
            return AudioFormatAdapter.s_Float32ToPcm(samples, InputSampleType.INT16).tobytes()
        except Exception as exc:
            raise RuntimeError(f"Recorded sound cannot be converted: {exc}") from exc
        finally:
            pass

    def m_write_frames(self, raw_chunk: np.ndarray, proc_chunk: np.ndarray) -> int:
        """Write identical sample count to both WAV files; returns frames written.

        Both chunks are converted first: when one fails, neither file gets longer. After the
        first failure the pair takes nothing more, so that the sound has no hole.
        """
        try:
            if self.__m_raw_wav is None or self.__m_proc_wav is None or self.__m_failure:
                return 0
            count = min(int(raw_chunk.shape[0]), int(proc_chunk.shape[0]))
            if count <= 0:
                return 0
            raw_bytes = WavTrackWriter.c_Float32ToPcm16Bytes(raw_chunk[:count])
            proc_bytes = WavTrackWriter.c_Float32ToPcm16Bytes(proc_chunk[:count])
            self.__m_raw_wav.writeframes(raw_bytes)
            self.__m_proc_wav.writeframes(proc_bytes)
            self.__m_frames_written += count
            return count
        except Exception as exc:
            self.__m_failure = str(exc) or type(exc).__name__
            return 0
        finally:
            pass

    def m_get_failure(self) -> str:
        """Return why the pair takes no more sound; empty while it does."""
        try:
            return self.__m_failure
        except Exception:
            return ""
        finally:
            pass

    def m_get_frames_written(self) -> int:
        """Return cumulative synchronized frames flushed to disk."""
        try:
            return self.__m_frames_written
        except Exception:
            return 0
        finally:
            pass

    def m_close_pair(self) -> ServiceResult[int]:
        """Finalize WAV headers and close both files, the second one also when the first fails."""
        written = self.__m_frames_written
        failures: list[str] = []
        try:
            for wav_file in (self.__m_raw_wav, self.__m_proc_wav):
                try:
                    if wav_file is not None:
                        wav_file.close()
                except Exception as exc:
                    failures.append(str(exc))
            if failures:
                return ServiceResult.s_Err(
                    RecorderConstants.MSG_WAV_CLOSE_FAILED.format(error="; ".join(failures)),
                    data=written,
                )
            return ServiceResult.s_Ok(written, RecorderConstants.MSG_WAV_PAIR_CLOSED)
        except Exception as exc:
            return ServiceResult.s_Err(
                RecorderConstants.MSG_WAV_CLOSE_FAILED.format(error=exc), data=written
            )
        finally:
            self.__m_raw_wav = None
            self.__m_proc_wav = None
