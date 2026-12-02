"""Loads the committed real vocal sample for smoke and integration tests."""

from pathlib import Path

import numpy as np
from scipy.io import wavfile


class SampleAudioConstants:
    """Sample location and geometry."""

    PATH: Path = Path(__file__).resolve().parents[1] / "samples" / "real_vocal_raw_48k.wav"
    RATE: int = 48000
    BLOCK: int = 128
    INT16_DIVISOR: float = 32768.0
    ECHO_DELAY_SAMPLES: int = 2400
    ECHO_GAIN: float = 0.5
    DC_OFFSET: float = 0.05


class SampleAudio:
    """Cached access to the real vocal recording and derived signals."""

    _cache: np.ndarray | None = None

    @classmethod
    def full(cls) -> np.ndarray:
        """Return the whole sample as mono float32 in [-1, 1]."""
        if cls._cache is None:
            rate, data = wavfile.read(str(SampleAudioConstants.PATH))
            assert rate == SampleAudioConstants.RATE
            arr = data.astype(np.float32)
            if data.dtype == np.int16:
                arr = arr / SampleAudioConstants.INT16_DIVISOR
            if arr.ndim > 1:
                arr = arr[:, 0]
            cls._cache = np.ascontiguousarray(arr, dtype=np.float32)
        return cls._cache

    @classmethod
    def seconds(cls, length_s: float, offset_s: float = 0.0) -> np.ndarray:
        """Return a copy of length_s seconds starting at offset_s, trimmed to whole blocks."""
        start = int(offset_s * SampleAudioConstants.RATE)
        count = int(length_s * SampleAudioConstants.RATE)
        clip = cls.full()[start : start + count]
        usable = (clip.shape[0] // SampleAudioConstants.BLOCK) * SampleAudioConstants.BLOCK
        return clip[:usable].copy()

    @classmethod
    def echo_of(cls, reference: np.ndarray) -> np.ndarray:
        """Delayed, attenuated copy of reference (a speaker-to-mic echo path)."""
        out = np.zeros_like(reference)
        d = SampleAudioConstants.ECHO_DELAY_SAMPLES
        out[d:] = SampleAudioConstants.ECHO_GAIN * reference[:-d]
        return out

    @classmethod
    def with_dc(cls, clip: np.ndarray) -> np.ndarray:
        """Return clip plus a constant DC offset."""
        return (clip + SampleAudioConstants.DC_OFFSET).astype(np.float32)

    @classmethod
    def write_wav(cls, path: Path, clip: np.ndarray) -> Path:
        """Write clip as 32-bit float WAV and return the path."""
        wavfile.write(str(path), SampleAudioConstants.RATE, clip.astype(np.float32))
        return path
