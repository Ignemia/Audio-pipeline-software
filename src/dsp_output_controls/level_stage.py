"""In-place level stage contract."""

from abc import ABC, abstractmethod

import numpy as np


class ILevelStage(ABC):
    """A pre-allocated, in-place level processing stage with explicit status returns."""

    @abstractmethod
    def configure(self, sample_rate: int) -> bool:
        """Rebuild sample-rate dependent coefficients and snap to the current target."""
        ...

    @abstractmethod
    def process_inplace(self, buf: np.ndarray, n: int) -> bool:
        """Apply the stage to buf[:n] in place."""
        ...

    @abstractmethod
    def reset(self) -> bool:
        """Snap to the current target and clear per-run state."""
        ...
