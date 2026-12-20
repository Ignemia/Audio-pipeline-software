"""Strategy: how an AudioNode moves between its processed and its bypassed output."""

from abc import ABC, abstractmethod

import numpy as np

from src.dsp_core.enums import BypassAction


class IBypassTransition(ABC):
    """Decides per block whether a node runs, and what the listener hears during a switch.

    The contract lives in dsp_core because AudioNode drives it and dsp_core may not import
    dsp_math, where the blending implementation lives. Every method runs on the DSP thread:
    no allocation, no blocking.
    """

    @abstractmethod
    def m_begin_block(self, enabled: bool) -> BypassAction:
        """Return what the node does with the next block, given the bypass switch position."""
        ...

    @abstractmethod
    def m_start_warmup(self, samples: int) -> bool:
        """After RESUME: keep the dry signal for at least samples, then bring the node in."""
        ...

    @abstractmethod
    def m_finish_block(self, dry: np.ndarray, wet: np.ndarray) -> np.ndarray:
        """Return the block to output: dry (node input), wet (node output), or their blend."""
        ...

    @abstractmethod
    def m_force_resume(self) -> bool:
        """The node was not called for a while: treat the next block as the first after a bypass."""
        ...

    @abstractmethod
    def m_configure(self, sample_rate: int) -> bool:
        """Adapt to a new sample rate; cancels a running transition."""
        ...

    @abstractmethod
    def m_reset(self) -> bool:
        """Forget all history; the next block adopts the switch position without a blend."""
        ...
