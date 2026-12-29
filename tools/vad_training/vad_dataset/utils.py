"""Audio loading and stable splitting helpers of VadDataset."""

import hashlib
import importlib
import importlib.util
from math import gcd
from pathlib import Path

import numpy as np

from src.dsp_math import DspUnitConverter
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
            if np.issubdtype(data.dtype, np.unsignedinteger):  # 8-bit WAV: silence is 128
                middle = (float(np.iinfo(data.dtype).max) + 1.0) / 2.0
                x = (x - middle) / middle
            elif np.issubdtype(data.dtype, np.integer):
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


def Vad_Frame_Level_Db(audio: np.ndarray) -> np.ndarray:
    """Return the level of every whole 20 ms frame in dBFS."""
    try:
        count = audio.shape[0] // K.HOP_SAMPLES
        frames = audio[: count * K.HOP_SAMPLES].astype(np.float64).reshape(count, K.HOP_SAMPLES)
        power = np.mean(frames**2, axis=1) + K.LEVEL_POWER_FLOOR
        return DspUnitConverter.s_PowerToDbArray(power)
    except Exception as exc:
        raise ValueError(f"Cannot measure frame levels: {exc}") from exc
    finally:
        pass


def Vad_Singing_Labels(clip: np.ndarray, excerpt: np.ndarray) -> np.ndarray:
    """Return 1 for every frame of excerpt that is sung, judged against the whole clip (KD-044).

    Silence is 35 dB below the loudest frame (Kroher et al., arXiv:1807.00069). In noisier clips
    the limit rises to just above the noise floor, but stays 20 dB below the loudest frame, so
    singing without pauses is not mistaken for noise.
    """
    try:
        levels = Vad_Frame_Level_Db(clip if clip.shape[0] >= K.HOP_SAMPLES else excerpt)
        loudest = float(np.max(levels))
        above_noise = float(np.percentile(levels, K.NOISE_PERCENTILE)) + K.NOISE_MARGIN_DB
        limit = max(
            loudest - K.SILENCE_BELOW_PEAK_DB,
            min(above_noise, loudest - K.SUNG_BELOW_PEAK_DB),
            K.SILENCE_FLOOR_DB,
        )
        return (Vad_Frame_Level_Db(excerpt) > limit).astype(np.float32)
    except Exception as exc:
        raise ValueError(f"Cannot label singing: {exc}") from exc
    finally:
        pass
