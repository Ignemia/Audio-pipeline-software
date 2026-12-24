"""Working arrays of one speech gate: delayed audio, gain ramp and output."""

import numpy as np

from src.dsp_math import ScratchBuffer


class GateScratchBuffers:
    """Allocated once; they grow only when a block exceeds their capacity."""

    def __init__(self, capacity: int) -> None:
        """capacity is the largest block that needs no growth."""
        try:
            self.__m_delayed: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.__m_gain: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.__m_out: np.ndarray = np.zeros(capacity, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize GateScratchBuffers") from exc
        finally:
            pass

    def m_ensure(self, sample_count: int) -> bool:
        """Grow all three arrays to hold sample_count samples."""
        try:
            self.__m_delayed = ScratchBuffer.s_Ensure(self.__m_delayed, sample_count)
            self.__m_gain = ScratchBuffer.s_Ensure(self.__m_gain, sample_count)
            self.__m_out = ScratchBuffer.s_Ensure(self.__m_out, sample_count)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_capacity(self) -> int:
        """Return how many samples fit without growth."""
        try:
            return int(self.__m_delayed.shape[0])
        except Exception:
            return 0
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
