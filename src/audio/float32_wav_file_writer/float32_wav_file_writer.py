"""Writes mono IEEE-float WAV files (format tag 3, fact chunk) so captures are bit-exact."""

import os
import struct
from pathlib import Path

import numpy as np

from src.dsp_core import ServiceResult, StatusCode


class Float32WavFileWriter:
    """Atomic .tmp + replace writer; WavTrackWriter stays the PCM16 recorder."""

    WAVE_FORMAT_IEEE_FLOAT: int = 3
    BITS_PER_SAMPLE: int = 32
    BYTES_PER_SAMPLE: int = 4
    FMT_CHUNK_SIZE: int = 18
    FACT_CHUNK_SIZE: int = 4
    CHANNELS: int = 1

    @staticmethod
    def s_Write(path: Path, samples: np.ndarray, sample_rate: int) -> ServiceResult[int]:
        """Write the samples as little-endian float32; returns the number of frames written."""
        tmp_path = path.with_name(path.name + ".tmp")
        try:
            if samples.size == 0:
                return ServiceResult.s_Err("No samples to write", code=StatusCode.INVALID_PARAMETER)
            if sample_rate <= 0:
                return ServiceResult.s_Err(
                    "Sample rate must be positive", code=StatusCode.INVALID_PARAMETER
                )
            data = np.ascontiguousarray(samples, dtype="<f4").tobytes()
            frames = len(data) // Float32WavFileWriter.BYTES_PER_SAMPLE
            block_align = Float32WavFileWriter.CHANNELS * Float32WavFileWriter.BYTES_PER_SAMPLE
            fmt = struct.pack(
                "<HHIIHHH",
                Float32WavFileWriter.WAVE_FORMAT_IEEE_FLOAT,
                Float32WavFileWriter.CHANNELS,
                sample_rate,
                sample_rate * block_align,
                block_align,
                Float32WavFileWriter.BITS_PER_SAMPLE,
                0,
            )
            body = b"".join(
                (
                    b"WAVE",
                    b"fmt ",
                    struct.pack("<I", Float32WavFileWriter.FMT_CHUNK_SIZE),
                    fmt,
                    b"fact",
                    struct.pack("<I", Float32WavFileWriter.FACT_CHUNK_SIZE),
                    struct.pack("<I", frames),
                    b"data",
                    struct.pack("<I", len(data)),
                    data,
                )
            )
            path.parent.mkdir(parents=True, exist_ok=True)
            with tmp_path.open("wb") as handle:
                handle.write(b"RIFF" + struct.pack("<I", len(body)) + body)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, path)
            return ServiceResult.s_Ok(frames)
        except OSError as exc:
            return ServiceResult.s_Err(f"WAV write failed: {exc}", code=StatusCode.ERROR)
        except Exception as exc:
            return ServiceResult.s_Err(f"WAV write failed: {exc}")
        finally:
            tmp_path.unlink(missing_ok=True)
