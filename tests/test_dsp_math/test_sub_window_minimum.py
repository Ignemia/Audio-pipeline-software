"""Unit tests for SubWindowMinimum spectral floor estimator."""

import numpy as np

from src.dsp_math import SubWindowMinimum
from tests.support.math_test_constants import MathTestConstants


class TestSubWindowMinimum:
    """Two-buffer sliding minimum behaviour."""

    def test_tracks_floor_and_forgets_old_minimum(self) -> None:
        """Verify sub-window minimum rotates out stale minima after subwindow advance."""
        try:
            tracker = SubWindowMinimum(MathTestConstants.BINS)
            low = np.full(MathTestConstants.BINS, 1.0, dtype=np.float32)
            high = np.full(MathTestConstants.BINS, 5.0, dtype=np.float32)
            tracker.m_prime(low)
            for _ in range(MathTestConstants.SUBWIN - 1):
                tracker.m_update(low, MathTestConstants.SUBWIN)
            assert np.all(tracker.m_get_minimum() == 1.0)
            for _ in range(MathTestConstants.SUBWIN * 3):
                tracker.m_update(high, MathTestConstants.SUBWIN)
            assert np.all(tracker.m_get_minimum() == 5.0)
        except Exception:
            raise
        finally:
            pass

    def test_reset_and_configure(self) -> None:
        """Verify reset clears bins to zero and m_configure resizes arrays."""
        try:
            tracker = SubWindowMinimum(MathTestConstants.BINS)
            tracker.m_prime(np.ones(MathTestConstants.BINS, dtype=np.float32))
            assert tracker.m_reset() is True
            assert np.all(tracker.m_get_minimum() == 0.0)
            assert tracker.m_configure(MathTestConstants.BINS * 2) is True
            assert tracker.m_get_minimum().shape == (MathTestConstants.BINS * 2,)
        except Exception:
            raise
        finally:
            pass
