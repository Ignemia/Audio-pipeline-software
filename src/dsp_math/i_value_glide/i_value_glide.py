"""Interface of the values that glide to a new setting without a click."""

from abc import ABC, abstractmethod

import numpy as np


class IValueGlide(ABC):
    """One value that moves to its target sample by sample over a smoothing time."""

    @abstractmethod
    def m_configure(self, sample_rate: int, smooth_ms: float) -> bool:
        """Take over a sample rate and a smoothing time; False when they are refused."""
        ...

    @abstractmethod
    def m_set_target(self, target: float) -> bool:
        """Set the value to glide to."""
        ...

    @abstractmethod
    def m_snap_to(self, value: float) -> bool:
        """Jump to value at once and rest there."""
        ...

    @abstractmethod
    def m_fill_ramp(self, dst: np.ndarray, count: int) -> bool:
        """Write the next count values into dst; raises when it cannot write all of them."""
        ...
