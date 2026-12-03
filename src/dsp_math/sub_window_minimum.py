"""Cohen-Berdugo two-buffer sliding minimum over a per-bin power stream."""

import numpy as np

from src.dsp_math.constants import DspConstants


class SubWindowMinimum:
    """Tracks the minimum of a stream over a window of L sub-windows using a running and a temporary
    buffer.
    """

    def __init__(self, bins: int) -> None:
        self._bins: int = bins
        self._smin: np.ndarray = np.zeros(self._bins, dtype=np.float32)
        self._stmp: np.ndarray = np.zeros(self._bins, dtype=np.float32)
        self._count: int = 0

    def configure(self, bins: int) -> bool:
        """Resize buffers when the bin count changes, then reset."""
        if bins != self._bins:
            self._bins = bins
            self._smin = np.zeros(self._bins, dtype=np.float32)
            self._stmp = np.zeros(self._bins, dtype=np.float32)
        return self.reset()

    def reset(self) -> bool:
        """Zero both buffers and the sub-window counter."""
        self._smin.fill(DspConstants.ZERO)
        self._stmp.fill(DspConstants.ZERO)
        self._count = 0
        return True

    def prime(self, values: np.ndarray) -> bool:
        """Seed both buffers with the first observation."""
        np.copyto(self._smin, values, casting="unsafe")
        np.copyto(self._stmp, values, casting="unsafe")
        return True

    def update(self, values: np.ndarray, sub_window_hops: int) -> bool:
        """Advance one hop; at a sub-window boundary the temporary buffer becomes the new minimum.
        """
        self._count += 1
        if self._count >= sub_window_hops:
            np.minimum(self._stmp, values, out=self._smin)
            np.copyto(self._stmp, values, casting="unsafe")
            self._count = 0
        else:
            np.minimum(self._smin, values, out=self._smin)
            np.minimum(self._stmp, values, out=self._stmp)
        return True

    def get_minimum(self) -> np.ndarray:
        """Return the current minimum estimate (live buffer, do not mutate)."""
        return self._smin
