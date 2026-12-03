"""Crossfade mixer."""

import math

import numpy as np

from src.dsp_core import (
    DspBaseConstants,
)
from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_math import DspConstants


class CrossfadeMixer:
    """Pre-allocated 5 ms raised-cosine crossfader preventing clicks across audition switches."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        crossfade_ms: float = AuditionConstants.CROSSFADE_MS,
    ) -> None:
        self._crossfade_ms: float = max(0.5, crossfade_ms)
        self._fade_len: int = AuditionConstants.MIN_CROSSFADE_SAMPLES
        self._weights: np.ndarray = np.zeros(self._fade_len, dtype=np.float32)
        self._cursor: int = 0
        self._active: bool = False
        self.configure(sample_rate=sample_rate)

    def configure(self, sample_rate: int) -> bool:
        """Pre-compute raised-cosine fade LUT for sample_rate (240 samples @ 48 kHz)."""
        computed = round((self._crossfade_ms / DspConstants.MS_PER_SEC) * float(sample_rate))
        self._fade_len = max(AuditionConstants.MIN_CROSSFADE_SAMPLES, computed)
        indices = np.arange(self._fade_len, dtype=np.float64)
        denom = float(max(1, self._fade_len - 1))
        lut = DspConstants.HALF * (DspConstants.UNITY - np.cos(math.pi * indices / denom))
        self._weights = lut.astype(np.float32)
        self._cursor = 0
        self._active = False
        return True

    def get_fade_length(self) -> int:
        """Return crossfade length in samples."""
        return self._fade_len

    def is_transitioning(self) -> bool:
        """Return True while an active crossfade transition is in progress."""
        return self._active

    def trigger_transition(self) -> bool:
        """Arm a fresh raised-cosine fade starting at sample 0."""
        self._cursor = 0
        self._active = True
        return True

    def blend(
        self,
        prev_buffer: np.ndarray,
        next_buffer: np.ndarray,
        out_buffer: np.ndarray,
    ) -> bool:
        """Blend prev_buffer into next_buffer across multi-block boundaries into out_buffer."""
        n = int(next_buffer.shape[0])
        if not self._active or self._cursor >= self._fade_len:
            out_buffer[:n] = next_buffer
            self._active = False
            return False

        remaining = self._fade_len - self._cursor
        blend_n = n if n <= remaining else remaining
        w = self._weights[self._cursor : self._cursor + blend_n]
        out_buffer[:blend_n] = (DspConstants.UNITY - w) * prev_buffer[:blend_n] + w * next_buffer[
            :blend_n
        ]

        if blend_n < n:
            out_buffer[blend_n:n] = next_buffer[blend_n:n]

        self._cursor += blend_n
        if self._cursor >= self._fade_len:
            self._active = False
        return True

    def reset(self) -> bool:
        """Cancel any active transition."""
        self._cursor = 0
        self._active = False
        return True
