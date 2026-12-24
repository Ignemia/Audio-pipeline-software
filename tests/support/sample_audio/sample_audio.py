"""Cached access to the real vocal recording and derived signals."""

from pathlib import Path
from typing import ClassVar

import numpy as np
from scipy.io import wavfile

from tests.support.sample_audio_constants import SampleAudioConstants


class SampleAudio:
    """Cached access to the real vocal recording and derived signals."""

    CACHE: ClassVar[dict[Path, np.ndarray]] = {}

    @staticmethod
    def c_Load(path: Path) -> np.ndarray:
        """Return one whole recording as mono float32 in [-1, 1]."""
        try:
            if path not in SampleAudio.CACHE:
                rate, data = wavfile.read(str(path))
                assert rate == SampleAudioConstants.RATE
                arr = data.astype(np.float32)
                if data.dtype == np.int16:
                    arr = arr / SampleAudioConstants.INT16_DIVISOR
                if arr.ndim > 1:
                    arr = arr[:, 0]
                SampleAudio.CACHE[path] = np.ascontiguousarray(arr, dtype=np.float32)
            return SampleAudio.CACHE[path]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Full() -> np.ndarray:
        """Return the whole default sample."""
        try:
            return SampleAudio.c_Load(SampleAudioConstants.PATH)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Named(name: str, length_s: float) -> np.ndarray:
        """Return a copy of the first length_s seconds of the named recording."""
        try:
            path = SampleAudioConstants.FOLDER / f"{name}{SampleAudioConstants.FILE_SUFFIX}"
            return SampleAudio.c_Load(path)[: int(length_s * SampleAudioConstants.RATE)].copy()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Seconds(length_s: float, offset_s: float = 0.0) -> np.ndarray:
        """Return a copy of length_s seconds starting at offset_s, trimmed to whole blocks."""
        try:
            start = int(offset_s * SampleAudioConstants.RATE)
            count = int(length_s * SampleAudioConstants.RATE)
            clip = SampleAudio.s_Full()[start : start + count]
            usable = (clip.shape[0] // SampleAudioConstants.BLOCK) * SampleAudioConstants.BLOCK
            return clip[:usable].copy()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_EchoOf(reference: np.ndarray) -> np.ndarray:
        """Delayed, attenuated copy of reference (a speaker-to-mic echo path)."""
        try:
            out = np.zeros_like(reference)
            d = SampleAudioConstants.ECHO_DELAY_SAMPLES
            out[d:] = SampleAudioConstants.ECHO_GAIN * reference[:-d]
            return out
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_WithDc(clip: np.ndarray) -> np.ndarray:
        """Return clip plus a constant DC offset."""
        try:
            return (clip + SampleAudioConstants.DC_OFFSET).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_WriteWav(path: Path, clip: np.ndarray) -> Path:
        """Write clip as 32-bit float WAV and return the path."""
        try:
            wavfile.write(str(path), SampleAudioConstants.RATE, clip.astype(np.float32))
            return path
        except Exception:
            raise
        finally:
            pass
