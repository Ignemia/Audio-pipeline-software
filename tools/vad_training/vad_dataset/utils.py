"""Audio loading of VadDataset."""

from math import gcd
from pathlib import Path

import numpy as np

from src.dsp_cli import WavFileIo
from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.vad_training_constants import VadTrainingConstants


def Vad_Load_Audio16k(path: str) -> np.ndarray:
    """Read an audio file as mono float32 at 16 kHz: WAV itself, FLAC and OGG with soundfile."""
    try:
        from scipy.signal import resample_poly

        if Path(path).suffix.lower() == ".wav":
            read = WavFileIo.s_Read(Path(path))
            clip = read.m_get_data()
            if read.m_is_err() or clip is None:
                raise ValueError(read.m_get_message())
            x, rate = np.stack(clip.m_channels, axis=1), clip.m_sample_rate
        else:
            soundfile = OptionalModuleHost().m_require("soundfile")
            x, rate = soundfile.read(path, dtype="float32")
        if x.ndim > 1:
            x = x.mean(axis=1)
        if rate != VadTrainingConstants.SAMPLE_RATE:
            div = gcd(rate, VadTrainingConstants.SAMPLE_RATE)
            upsampled = resample_poly(x, VadTrainingConstants.SAMPLE_RATE // div, rate // div)
            x = upsampled.astype(np.float32)
        return x
    except Exception as exc:
        raise OSError(f"Cannot read audio file {path}: {exc}") from exc
    finally:
        pass
