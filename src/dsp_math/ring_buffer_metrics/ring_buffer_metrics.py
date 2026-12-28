"""Immutable telemetry snapshot for a single SpscRingBuffer."""

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.ring_buffer_constants import RingBufferConstants
from src.dsp_math.ring_buffer_keys import RingBufferKeys


class RingBufferMetrics:
    """Holds the fill level and loss counts read from a ring buffer."""

    def __init__(
        self,
        capacity: int,
        unread_samples: int,
        overrun_count: int,
        underrun_count: int,
    ) -> None:
        """Initialize ring buffer metrics snapshot."""
        try:
            self.__m_capacity: int = capacity
            self.__m_unread_samples: int = unread_samples
            self.__m_overrun_count: int = overrun_count
            self.__m_underrun_count: int = underrun_count
            self.__m_fill_ratio: float = (
                float(unread_samples) / float(capacity)
                if capacity > 0
                else DspConstants.ZERO
            )
        except Exception as exc:
            raise RuntimeError(f"Failed initializing RingBufferMetrics: {exc}") from exc
        finally:
            pass

    def m_get_capacity(self) -> int:
        """Return total sample capacity."""
        try:
            return self.__m_capacity
        except Exception:
            return 0
        finally:
            pass

    def m_get_unread_samples(self) -> int:
        """Return currently queued unread samples."""
        try:
            return self.__m_unread_samples
        except Exception:
            return 0
        finally:
            pass

    def m_get_fill_ratio(self) -> float:
        """Return normalized fill ratio in [0.0, 1.0]."""
        try:
            return self.__m_fill_ratio
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_overrun_count(self) -> int:
        """Return cumulative producer overrun events."""
        try:
            return self.__m_overrun_count
        except Exception:
            return 0
        finally:
            pass

    def m_get_underrun_count(self) -> int:
        """Return cumulative consumer underrun events."""
        try:
            return self.__m_underrun_count
        except Exception:
            return 0
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize ring buffer diagnostics to a JSON-safe dictionary."""
        try:
            return {
                RingBufferKeys.CAPACITY: self.__m_capacity,
                RingBufferKeys.UNREAD_SAMPLES: self.__m_unread_samples,
                RingBufferKeys.FILL_RATIO: round(
                    self.__m_fill_ratio, RingBufferConstants.FILL_RATIO_DECIMALS
                ),
                RingBufferKeys.OVERRUN_COUNT: self.__m_overrun_count,
                RingBufferKeys.UNDERRUN_COUNT: self.__m_underrun_count,
            }
        except Exception:
            return {}
        finally:
            pass
