"""Multi-channel float32 audio clip carrier."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True, eq=False)
class AudioClip:
    """Multi-channel float32 audio: one 1-D array per channel."""

    m_sample_rate: int
    m_channels: list[np.ndarray]

    def m_get_frames(self) -> int:
        """Return samples per channel."""
        try:
            return int(self.m_channels[0].shape[0]) if self.m_channels else 0
        except Exception:
            return 0
        finally:
            pass

    def m_get_channel_count(self) -> int:
        """Return number of channels."""
        try:
            return len(self.m_channels)
        except Exception:
            return 0
        finally:
            pass
