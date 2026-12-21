"""A small network with memory: features in, control values out, one step per 20 ms hop."""

from abc import ABC, abstractmethod

import numpy as np


class SpeechNetwork(ABC):
    """Stateful network; the main one gives 7 values, a sound network gives 1."""

    @abstractmethod
    def m_step_into(self, features: np.ndarray, out: np.ndarray) -> bool:
        """Advance one hop and write every output in (-1, 1); False on unusable input."""
        ...

    @abstractmethod
    def m_get_output_count(self) -> int:
        """Return how many values m_step_into writes."""
        ...

    @abstractmethod
    def m_get_weight_count(self) -> int:
        """Return the number of trained values (links, biases, time constants)."""
        ...

    @abstractmethod
    def m_reset(self) -> bool:
        """Clear the memory."""
        ...
