"""Split rule, clip loading and signal helpers scoped to FormantSceneMixer."""

import hashlib
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve, resample_poly

from tools.app_log import AppLog
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.speaker_band_labeler import SpeakerBandLabeler
from tools.vad_training.torch_module_host import TorchModuleHost

TRAIN, DEV, SEALED = "train", "dev", "sealed"
WHISPERS: str = "whisper"  # folder of the whisper recordings: <source>/<train or dev>/<speaker>
SONGS: str = "singing"  # the same for singing
VOICE_BINS: slice = slice(6, 140)  # 300 to 7000 Hz of a 20 ms spectrum


def Formant_Split_Of(path: str) -> str:
    """Return train, dev or sealed for a clip path; sealed clips are never read by these tools.

    LibriSpeech is split by folder, MUSAN and room responses by a hash of the file name, FSD50K
    by its own dev/eval parts, whisper recordings by folder (whole speakers), and everything
    under sealed/ stays sealed.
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
        for folder in (WHISPERS, SONGS):
            if folder in parts:
                return TRAIN if parts[parts.index(folder) + 2] == TRAIN else DEV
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
    except Exception as exc:
        return AppLog.s_Handled(exc, 1e-6)
    finally:
        pass


def Formant_Whisper_Marks(audio: np.ndarray) -> np.ndarray:
    """Return which 20 ms hops of a whisper recording hold whisper; none when hiss covers it.

    A hop counts when it is well above the clip's own background, so that a pause filled with
    hiss is not taught as whisper. Only the voice's range is compared: rumble says nothing.
    """
    try:
        hops = audio.shape[0] // K.HOP_SAMPLES
        if hops < 5:
            return np.zeros(hops, dtype=bool)
        frames = audio[: hops * K.HOP_SAMPLES].reshape(hops, K.HOP_SAMPLES)
        power = np.abs(np.fft.rfft(frames * np.hanning(K.HOP_SAMPLES), axis=1)) ** 2
        levels = 10.0 * np.log10(power[:, VOICE_BINS].sum(axis=1) + 1e-9)
        levels = np.convolve(np.pad(levels, 1, "edge"), np.full(3, 1.0 / 3.0), "valid")
        background, loud = np.percentile(levels, (5.0, 95.0))
        if loud - background < K.WHISPER_CONTRAST_DB:
            return np.zeros(hops, dtype=bool)
        above = background + K.WHISPER_LABEL_ABOVE * (loud - background)
        return levels > max(above, loud - K.WHISPER_LABEL_BELOW_DB)
    except Exception as exc:
        raise ValueError(f"whispers cannot be labelled: {exc}") from exc
    finally:
        pass


def Formant_Speaker_Shares(speakers: list[str]) -> np.ndarray:
    """Return how often each clip is drawn: a speaker by the root of their number of clips.

    One person with many recordings is then heard more often, but does not drown the others.
    """
    try:
        counts = {speaker: speakers.count(speaker) for speaker in set(speakers)}
        shares = np.array([counts[speaker] ** -0.5 for speaker in speakers], dtype=np.float64)
        return shares / shares.sum() if speakers else shares
    except Exception as exc:
        raise ValueError(f"speakers cannot be weighed: {exc}") from exc
    finally:
        pass


def Formant_Source_Shares(entries: list[ManifestEntry]) -> np.ndarray:
    """Return how often each singing clip is drawn: sources by their set share, singers by root."""
    try:
        shares = np.zeros(len(entries), dtype=np.float64)
        for source, wanted in K.SINGING_SOURCES.items():
            held = [place for place, entry in enumerate(entries) if entry.m_source == source]
            if held:
                shares[held] = wanted * Formant_Speaker_Shares(
                    [entries[place].m_speaker_id for place in held]
                )
        return shares / shares.sum() if shares.any() else shares
    except Exception as exc:
        raise ValueError(f"singing cannot be weighed: {exc}") from exc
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
    except Exception as exc:
        return AppLog.s_Handled(exc, audio)
    finally:
        pass
