"""What the block processor needs from the hardware outputs."""

from abc import ABC, abstractmethod

import numpy as np


class IOutputBlockSink(ABC):
    """Interface that hides HardwareOutputBus from the DSP worker's code."""

    @abstractmethod
    def m_push(self, master_block: np.ndarray | None, monitor_block: np.ndarray | None) -> bool:
        """Take the block of each output without waiting; None is skipped."""
        raise NotImplementedError
