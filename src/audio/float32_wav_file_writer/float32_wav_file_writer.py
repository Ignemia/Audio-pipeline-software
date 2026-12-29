"""Writes mono IEEE-float WAV files (format tag 3, fact chunk) so captures are bit-exact."""

import io
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.audio.recorder_constants import RecorderConstants
from src.common import AtomicFileWriter
from src.dsp_core import ServiceResult, StatusCode


class Float32WavFileWriter:
    """Atomic .tmp + replace writer; WavTrackWriter stays the PCM16 recorder."""

    @staticmethod
    def s_Write(path: Path, samples: np.ndarray, sample_rate: int) -> ServiceResult[int]:
        """Write the samples as little-endian float32; returns the number of frames written."""
        try:
            if samples.size == 0:
                return ServiceResult.s_Err(
                    RecorderConstants.MSG_WAV_NO_SAMPLES, code=StatusCode.INVALID_PARAMETER
                )
            if sample_rate <= 0:
                return ServiceResult.s_Err(
                    RecorderConstants.MSG_WAV_BAD_RATE, code=StatusCode.INVALID_PARAMETER
                )
            mono = np.ascontiguousarray(samples, dtype="<f4").reshape(-1)
            buffer = io.BytesIO()
            wavfile.write(buffer, sample_rate, mono)  # float32: format tag 3 and a fact chunk
            AtomicFileWriter.s_Write(path, buffer.getvalue())
            frames = mono.shape[0]
            return ServiceResult.s_Ok(frames)
        except OSError as exc:
            return ServiceResult.s_Err(f"WAV write failed: {exc}", code=StatusCode.ERROR)
        except Exception as exc:
            return ServiceResult.s_Err(f"WAV write failed: {exc}")
        finally:
            pass
