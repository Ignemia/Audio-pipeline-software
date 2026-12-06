"""Multi-channel float32 audio clip carrier."""

import numpy as np


class AudioClip:
    """Multi-channel float32 audio: one 1-D array per channel."""

    def __init__(self, sample_rate: int, channels: list[np.ndarray]) -> None:
        """Initialize clip sample rate and channel buffers."""
        try:
            self.m_sample_rate: int = sample_rate
            self.m_channels: list[np.ndarray] = channels
        except Exception as exc:
            raise ValueError("Failed to initialize AudioClip") from exc
        finally:
            pass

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

