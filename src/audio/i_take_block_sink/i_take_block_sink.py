"""What the block processor needs from the recorder."""

from abc import ABC, abstractmethod

import numpy as np


class ITakeBlockSink(ABC):
    """Interface that hides DualTrackRecorderService from the DSP worker's code."""

    @abstractmethod
    def m_is_recording(self) -> bool:
        """Return True while a take is running."""
        raise NotImplementedError

    @abstractmethod
    def m_push_aligned_pair(
        self, raw_samples: np.ndarray, processed_samples: np.ndarray, delay_samples: int = 0
    ) -> int:
        """Take one raw and one processed block of the same length, without waiting.

        delay_samples says how far the processed sound is behind the raw sound.
        """
        raise NotImplementedError

    @abstractmethod
    def m_set_stream_format(self, sample_rate: int, block_frames: int) -> bool:
        """Prepare the sink for the engine's rate and its largest block."""
        raise NotImplementedError
