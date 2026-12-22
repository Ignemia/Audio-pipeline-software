"""Split rule, clip loading and signal helpers scoped to FormantSceneMixer."""

import hashlib
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve, resample_poly

from tools.vad_training.speaker_band_labeler import SpeakerBandLabeler
from tools.vad_training.torch_module_host import TorchModuleHost

TRAIN, DEV, SEALED = "train", "dev", "sealed"


def Formant_Split_Of(path: str) -> str:
    """Return train, dev or sealed for a clip path; sealed clips are never read by these tools.

    LibriSpeech is split by folder, MUSAN and room responses by a hash of the file name, FSD50K
    by its own dev/eval parts, and everything under sealed/ stays sealed.
    """
    try:
        parts = Path(path).as_posix().split("/")
        if SEALED in parts:
            return SEALED
        if "librispeech" in parts:
            folder = parts[parts.index("librispeech") + 1]
            return TRAIN if folder == TRAIN else DEV
        if "fsd50k" in parts:
            return TRAIN if parts[parts.index("fsd50k") + 1] == "dev" else DEV
        if "ears" in parts or "esc50" in parts:
            return DEV
        bucket = int(hashlib.md5(parts[-1].encode()).hexdigest(), 16) % 10
        return DEV if bucket < 2 else TRAIN
    except Exception as exc:
        raise ValueError(f"cannot split '{path}': {exc}") from exc
    finally:
        pass


def Formant_Default_Loader(path: str) -> np.ndarray:
    """Read an audio file as mono float32 at 16 kHz."""
    try:
        soundfile = TorchModuleHost().m_require("soundfile")
        audio, rate = soundfile.read(path, dtype="float32", always_2d=True)
        mono = audio.mean(axis=1)
        if rate != 16000:
            signal = TorchModuleHost().m_require("scipy.signal")
            divisor = np.gcd(rate, 16000)
            mono = signal.resample_poly(mono, 16000 // divisor, rate // divisor).astype(np.float32)
        return mono
    except Exception as exc:
        raise RuntimeError(f"cannot read '{path}': {exc}") from exc
    finally:
        pass


def Formant_Shift_Voice(audio: np.ndarray, shift: float) -> np.ndarray:
    """Play a voice faster (above 1) or slower: a virtual speaker of another size."""
    try:
        if shift == 1.0 or audio.shape[0] < 2:
            return audio
        parts = Fraction(1.0 / shift).limit_denominator(100)
        return resample_poly(audio, parts.numerator, parts.denominator).astype(np.float32)
    except Exception as exc:
        raise ValueError(f"voice cannot be shifted: {exc}") from exc
    finally:
        pass


def Formant_Shift_Bands(bands: np.ndarray, shift: float) -> np.ndarray:
    """Return a speaker's bands after the shift, inside the limits the network can express."""
    try:
        moved = bands.copy()
        if shift == 1.0:
            return moved
        for formant in range(bands.shape[0]):
            low, width = bands[formant] * shift
            if np.isfinite(low):
                moved[formant] = SpeakerBandLabeler.c_Clamp(formant, low, low + width)
        return moved
    except Exception as exc:
        raise ValueError(f"bands cannot be shifted: {exc}") from exc
    finally:
        pass


def Formant_Rms(audio: np.ndarray) -> float:
    """Return the RMS level with a tiny floor."""
    try:
        return float(np.sqrt(np.mean(audio**2) + 1e-12))
    except Exception:
        return 1e-6
    finally:
        pass


def Formant_Apply_Room(audio: np.ndarray, response: np.ndarray) -> np.ndarray:
    """Convolve with a room response, aligned at its direct sound so labels stay in place."""
    try:
        if response.shape[0] == 0 or float(np.max(np.abs(response))) <= 0.0:
            return audio
        start = int(np.argmax(np.abs(response)))
        wet = fftconvolve(audio, response)[start : start + audio.shape[0]]
        if wet.shape[0] < audio.shape[0]:
            wet = np.pad(wet, (0, audio.shape[0] - wet.shape[0]))
        return (wet * (Formant_Rms(audio) / Formant_Rms(wet))).astype(np.float32)
    except Exception:
        return audio
    finally:
        pass
