"""Audio loading of VadDataset."""

from math import gcd
from pathlib import Path

import numpy as np

from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.vad_training_constants import VadTrainingConstants


def Vad_Load_Audio16k(path: str) -> np.ndarray:
    """Read an audio file as mono float32 at 16 kHz: FLAC, OGG or WAV with soundfile, else WAV."""
    try:
        from scipy.io import wavfile
        from scipy.signal import resample_poly

        soundfile = OptionalModuleHost().m_get_module("soundfile").m_get_data()
        if soundfile is not None:
            x, rate = soundfile.read(path, dtype="float32")
        else:
            rate, data = wavfile.read(Path(path))
            x = data.astype(np.float32)
            if np.issubdtype(data.dtype, np.unsignedinteger):  # 8-bit WAV: silence is 128
                middle = (float(np.iinfo(data.dtype).max) + 1.0) / 2.0
                x = (x - middle) / middle
            elif np.issubdtype(data.dtype, np.integer):
                x /= float(np.iinfo(data.dtype).max)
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
