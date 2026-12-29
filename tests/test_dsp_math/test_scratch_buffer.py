"""ScratchBuffer growth helper tests (refactor stage S4.4-B)."""

import tracemalloc
from typing import Any

import numpy as np
import pytest

from src.dsp_math import ScratchBuffer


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

    def test_no_allocation_in_steady_state(self) -> None:
        """Verify repeated calls in steady state allocate negligible heap memory."""
        try:
            small = 128
            big = 512
            alloc_limit = 8192
            arr = np.zeros(big, dtype=np.float32)
            ScratchBuffer.s_Ensure(arr, small)
            tracemalloc.start()
            before = tracemalloc.take_snapshot()
            for _ in range(100):
                ScratchBuffer.s_Ensure(arr, small)
            after = tracemalloc.take_snapshot()
            tracemalloc.stop()
            grown = sum(
                s.size_diff for s in after.compare_to(before, "filename") if s.size_diff > 0
            )
            assert grown < alloc_limit
        except Exception:
            raise
        finally:
            pass
