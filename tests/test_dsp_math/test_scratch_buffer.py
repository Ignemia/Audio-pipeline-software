"""ScratchBuffer growth helper tests (refactor stage S4.4-B)."""

from typing import Any

import numpy as np
import pytest

from src.dsp_math import ScratchBuffer
from tests.support.allocation_meter import AllocationMeter


class TestScratchBuffer:
    """Growth only when needed, dtype preserved, fill honoured."""

    def test_returns_same_object_when_large_enough(self) -> None:
        """Verify s_Ensure returns existing ndarray instance when capacity suffices."""
        try:
            small = 128
            big = 512
            arr = np.zeros(big, dtype=np.float32)
            assert ScratchBuffer.s_Ensure(arr, small) is arr
            assert ScratchBuffer.s_Ensure(arr, big) is arr
        except Exception:
            raise
        finally:
            pass

    def test_grows_with_dtype_and_fill(self) -> None:
        """Verify s_Ensure grows array preserving dtype and optional fill value."""
        try:
            small = 128
            big = 512
            fill = 1.0
            arr = np.zeros(small, dtype=np.float64)
            grown = ScratchBuffer.s_Ensure(arr, big, fill)
            assert grown.shape[0] == big and grown.dtype == np.float64
            assert np.all(grown == fill)
            assert ScratchBuffer.s_Ensure(arr, big).sum() == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_wrong_input_raises(self) -> None:
        """No array, a negative length or a used count outside the array is refused at once."""
        try:
            missing: Any = None
            arr = np.zeros(8, dtype=np.float32)
            for bad in (
                lambda: ScratchBuffer.s_Ensure(missing, 4),
                lambda: ScratchBuffer.s_Ensure(arr, -1),
                lambda: ScratchBuffer.s_GrowKeeping(missing, 4, 0),
                lambda: ScratchBuffer.s_GrowKeeping(arr, -1, 0),
                lambda: ScratchBuffer.s_GrowKeeping(arr, 16, 9),
                lambda: ScratchBuffer.s_GrowKeeping(arr, 16, -1),
            ):
                with pytest.raises(RuntimeError):
                    bad()
        except Exception:
            raise
        finally:
            pass

    def test_grow_keeping_carries_the_used_part(self) -> None:
        """A grown buffer starts with the used samples; a large enough one stays itself."""
        try:
            arr = np.arange(1, 9, dtype=np.float64)
            assert ScratchBuffer.s_GrowKeeping(arr, 8, 3) is arr
            grown = ScratchBuffer.s_GrowKeeping(arr, 12, 3)
            assert grown.dtype == np.float64
            np.testing.assert_array_equal(grown, [1, 2, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0])
        except Exception:
            raise
        finally:
            pass

    def test_steps_count_from_one_after_growth(self) -> None:
        """A grown array of steps counts through to its end; a large enough one stays itself."""
        try:
            steps = ScratchBuffer.s_EnsureSteps(np.zeros(0, dtype=np.float32), 3)
            assert ScratchBuffer.s_EnsureSteps(steps, 2) is steps
            grown = ScratchBuffer.s_EnsureSteps(steps, 5)
            assert grown.dtype == np.float32
            np.testing.assert_array_equal(grown, [1, 2, 3, 4, 5])
        except Exception:
            raise
        finally:
            pass

    def test_no_allocation_in_steady_state(self) -> None:
        """Verify a large enough array is handed back without a new one, not even for a moment."""
        try:
            size = 4096
            arr = np.zeros(2 * size, dtype=np.float32)
            for ask in (
                lambda: ScratchBuffer.s_Ensure(arr, size),
                lambda: ScratchBuffer.s_Ensure(arr, size, 1.0),
                lambda: ScratchBuffer.s_GrowKeeping(arr, size, size),
            ):
                ask()
                assert AllocationMeter.s_PeakBytes(ask, repeats=100) < size // 4
        except Exception:
            raise
        finally:
            pass
