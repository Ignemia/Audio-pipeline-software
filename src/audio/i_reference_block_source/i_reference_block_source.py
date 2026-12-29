"""What the block processor needs from the speaker capture."""

from abc import ABC, abstractmethod

import numpy as np

from src.audio.enums import LoopbackReadState
from src.dsp_core import ServiceResult


class IReferenceBlockSource(ABC):
    """Interface that hides LoopbackReferenceService from the DSP worker's code."""

    @abstractmethod
    def m_read_aligned_block(self, dst: np.ndarray, count: int) -> LoopbackReadState:
        """Fill count samples without waiting; without speaker sound they are zero."""
        raise NotImplementedError

    @abstractmethod
    def m_update_sample_rate(self, sample_rate: int, block_size: int) -> ServiceResult[bool]:
        """Prepare the source for the engine's rate and block size."""
        raise NotImplementedError
