"""What the block processor needs from the browser monitor."""

from abc import ABC, abstractmethod

import numpy as np

from src.dsp_math import RingBufferMetrics


class IMonitorBlockSink(ABC):
    """Interface that hides BrowserAudioStreamService from the DSP worker's code."""

    @abstractmethod
    def m_push_monitor_block(self, samples: np.ndarray) -> int:
        """Take one monitor block without waiting; returns how many samples were taken."""
        raise NotImplementedError

    @abstractmethod
    def m_set_sample_rate(self, sample_rate: int) -> bool:
        """Prepare the sink for the engine's rate."""
        raise NotImplementedError

    @abstractmethod
    def m_get_ring_metrics(self) -> RingBufferMetrics:
        """Return the counters of the sink's ring."""
        raise NotImplementedError
