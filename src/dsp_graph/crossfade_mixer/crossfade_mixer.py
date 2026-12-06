"""Crossfade mixer."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_math import DspConstants


class CrossfadeMixer:
    """Pre-allocated 5 ms raised-cosine crossfader preventing clicks on switch."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        crossfade_ms: float = AuditionConstants.CROSSFADE_MS,
    ) -> None:
        """Initialize raised-cosine crossfade mixer."""
        try:
            self.__m_crossfade_ms: float = max(0.5, crossfade_ms)
            self.__m_fade_len: int = AuditionConstants.MIN_CROSSFADE_SAMPLES
            self.__m_weights: np.ndarray = np.zeros(self.__m_fade_len, dtype=np.float32)
            self.__m_cursor: int = 0
            self.__m_active: bool = False
            self.m_configure(sample_rate=sample_rate)
        except Exception as exc:
            raise RuntimeError("Failed to initialize CrossfadeMixer") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Pre-compute raised-cosine fade LUT for sample_rate."""
        try:
            computed = round(
                (self.__m_crossfade_ms / DspConstants.MS_PER_SEC) * float(sample_rate)
            )
            self.__m_fade_len = max(AuditionConstants.MIN_CROSSFADE_SAMPLES, computed)
            indices = np.arange(self.__m_fade_len, dtype=np.float64)
            denom = float(max(1, self.__m_fade_len - 1))
            lut = DspConstants.HALF * (DspConstants.UNITY - np.cos(math.pi * indices / denom))
            self.__m_weights = lut.astype(np.float32)
            self.__m_cursor = 0
            self.__m_active = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_fade_length(self) -> int:
        """Return crossfade length in samples."""
        try:
            return self.__m_fade_len
        except Exception:
            return AuditionConstants.MIN_CROSSFADE_SAMPLES
        finally:
            pass

    def m_is_transitioning(self) -> bool:
        """Return True while an active crossfade transition is in progress."""
        try:
            return self.__m_active
        except Exception:
            return False
        finally:
            pass

    def m_trigger_transition(self) -> bool:
        """Arm a fresh raised-cosine fade starting at sample 0."""
        try:
            self.__m_cursor = 0
            self.__m_active = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_blend(
        self,
        prev_buffer: np.ndarray,
        next_buffer: np.ndarray,
        out_buffer: np.ndarray,
    ) -> bool:
        """Blend prev_buffer into next_buffer across block boundaries into out_buffer."""
        try:
            if prev_buffer is None or next_buffer is None or out_buffer is None:
                return False
            n = int(next_buffer.shape[0])
            if not self.__m_active or self.__m_cursor >= self.__m_fade_len:
                out_buffer[:n] = next_buffer
                self.__m_active = False
                return False
            remaining = self.__m_fade_len - self.__m_cursor
            blend_n = n if n <= remaining else remaining
            w = self.__m_weights[self.__m_cursor : self.__m_cursor + blend_n]
            out_buffer[:blend_n] = (DspConstants.UNITY - w) * prev_buffer[
                :blend_n
            ] + w * next_buffer[:blend_n]
            if blend_n < n:
                out_buffer[blend_n:n] = next_buffer[blend_n:n]
            self.__m_cursor += blend_n
            if self.__m_cursor >= self.__m_fade_len:
                self.__m_active = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Cancel any active transition."""
        try:
            self.__m_cursor = 0
            self.__m_active = False
            return True
        except Exception:
            return False
        finally:
            pass

