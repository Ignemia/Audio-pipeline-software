"""RingBufferMetrics: the snapshot's values, fill ratio and dictionary."""

from src.dsp_math import RingBufferKeys, RingBufferMetrics


class TestRingBufferMetrics:
    """Read-only values taken from a ring buffer."""

    def test_values_and_rounded_dictionary(self) -> None:
        """The getters keep the exact ratio; the dictionary rounds it to four places."""
        try:
            metrics = RingBufferMetrics(1024, 341, 2, 5)
            assert metrics.m_get_capacity() == 1024 and metrics.m_get_unread_samples() == 341
            assert metrics.m_get_overrun_count() == 2 and metrics.m_get_underrun_count() == 5
            assert metrics.m_get_fill_ratio() == 341 / 1024
            assert metrics.m_to_dict() == {
                RingBufferKeys.CAPACITY: 1024,
                RingBufferKeys.UNREAD_SAMPLES: 341,
                RingBufferKeys.FILL_RATIO: 0.333,
                RingBufferKeys.OVERRUN_COUNT: 2,
                RingBufferKeys.UNDERRUN_COUNT: 5,
            }
        except Exception:
            raise
        finally:
            pass

    def test_no_capacity_means_empty(self) -> None:
        """A capacity of zero never divides."""
        try:
            assert RingBufferMetrics(0, 0, 0, 0).m_get_fill_ratio() == 0.0
        except Exception:
            raise
        finally:
            pass
