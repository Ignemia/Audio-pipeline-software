"""Audio loading and stable splitting helpers of VadDataset."""

import hashlib
import importlib
import importlib.util
from math import gcd
from pathlib import Path

import numpy as np

from tools.vad_training.vad_training_constants import VadTrainingConstants as K


def Vad_Load_Audio16k(path: str) -> np.ndarray:
    """Read an audio file as mono float32 at 16 kHz: FLAC, OGG or WAV with soundfile, else WAV."""
    try:
        from scipy.io import wavfile
        from scipy.signal import resample_poly

        if importlib.util.find_spec("soundfile") is not None:
            x, rate = importlib.import_module("soundfile").read(path, dtype="float32")
        else:
            rate, data = wavfile.read(Path(path))
            x = data.astype(np.float32)
            if np.issubdtype(data.dtype, np.integer):
                x /= float(np.iinfo(data.dtype).max)
        if x.ndim > 1:
            x = x.mean(axis=1)
        if rate != K.SAMPLE_RATE:
            div = gcd(rate, K.SAMPLE_RATE)
            x = resample_poly(x, K.SAMPLE_RATE // div, rate // div).astype(np.float32)
        return x
    except Exception as exc:
        raise OSError(f"Cannot read audio file {path}: {exc}") from exc
    finally:
        pass


def Vad_Split_Of(speaker_id: str) -> str:
    """Return 'train', 'val' or 'test' from a stable hash, so speakers never cross splits."""
    try:
        bucket = int(hashlib.md5(speaker_id.encode("utf-8")).hexdigest(), 16) % K.SPLIT_BUCKETS
        if bucket < K.TEST_FRACTION * K.SPLIT_BUCKETS:
            return "test"
        if bucket < (K.TEST_FRACTION + K.VAL_FRACTION) * K.SPLIT_BUCKETS:
            return "val"
        return "train"
    except Exception:
        return "train"
    finally:
        pass
