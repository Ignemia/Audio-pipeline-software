"""What it takes to score audio hop by hop: the part of a detector the training tools use."""

from abc import ABC, abstractmethod

import numpy as np


class IVadHopScorer(ABC):
    """A stateful scorer of fixed 16 kHz hops; VadModelRunner extends it for the app."""

    @abstractmethod
    def m_get_hop_samples(self) -> int:
        """Return the hop length in model-rate samples."""

    @abstractmethod
    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Write out[0] = P(speech), out[1] = P(singing) or NaN for one hop."""

    @abstractmethod
    def m_reset(self) -> bool:
        """Clear recurrent state and context."""
