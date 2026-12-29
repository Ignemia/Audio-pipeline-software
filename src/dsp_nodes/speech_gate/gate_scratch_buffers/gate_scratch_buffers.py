"""Working arrays of one speech gate: delayed audio, gain ramp and output."""

import numpy as np

from src.dsp_math import ScratchBufferSet


class GateScratchBuffers(ScratchBufferSet):
    """Allocated once; they grow only when a block exceeds their capacity."""

    def __init__(self, capacity: int) -> None:
        """capacity is the largest block that needs no growth."""
        try:
            super().__init__(capacity)
            self.__m_delayed: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.__m_gain: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.__m_out: np.ndarray = np.zeros(capacity, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize GateScratchBuffers") from exc
        finally:
            pass

    def m_get_delayed(self, sample_count: int) -> np.ndarray:
        """Return a view for the delayed microphone."""
        try:
            return self.__m_delayed[:sample_count]
        except Exception as exc:
            raise RuntimeError("No delayed buffer") from exc
        finally:
            pass

    def m_get_gain(self, sample_count: int) -> np.ndarray:
        """Return a view for the gain ramp."""
        try:
            return self.__m_gain[:sample_count]
        except Exception as exc:
            raise RuntimeError("No gain buffer") from exc
        finally:
            pass

    def m_get_out(self, sample_count: int) -> np.ndarray:
        """Return a view for the gated output."""
        try:
            return self.__m_out[:sample_count]
        except Exception as exc:
            raise RuntimeError("No output buffer") from exc
        finally:
            pass
