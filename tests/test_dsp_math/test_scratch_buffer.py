"""ScratchBuffer growth helper (refactor stage S4.4-B)."""

import tracemalloc

import numpy as np

from src.dsp_math import ScratchBuffer


class ScratchTestConstants:
    """Sizes and fills."""

    SMALL: int = 128
    BIG: int = 512
    FILL: float = 1.0
    ALLOC_LIMIT_BYTES: int = 8192


class TestScratchBuffer:
    """Growth only when needed, dtype preserved, fill honoured."""

    def test_returns_same_object_when_large_enough(self) -> None:
        arr = np.zeros(ScratchTestConstants.BIG, dtype=np.float32)
        assert ScratchBuffer.s_Ensure(arr, ScratchTestConstants.SMALL) is arr
        assert ScratchBuffer.s_Ensure(arr, ScratchTestConstants.BIG) is arr

    def test_grows_with_dtype_and_fill(self) -> None:
        arr = np.zeros(ScratchTestConstants.SMALL, dtype=np.float64)
        grown = ScratchBuffer.s_Ensure(arr, ScratchTestConstants.BIG, ScratchTestConstants.FILL)
        assert grown.shape[0] == ScratchTestConstants.BIG and grown.dtype == np.float64
        assert np.all(grown == ScratchTestConstants.FILL)
        assert ScratchBuffer.s_Ensure(arr, ScratchTestConstants.BIG).sum() == 0.0

    def test_no_allocation_in_steady_state(self) -> None:
        arr = np.zeros(ScratchTestConstants.BIG, dtype=np.float32)
        ScratchBuffer.s_Ensure(arr, ScratchTestConstants.SMALL)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for _ in range(100):
            ScratchBuffer.s_Ensure(arr, ScratchTestConstants.SMALL)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        grown = sum(s.size_diff for s in after.compare_to(before, "filename") if s.size_diff > 0)
        assert grown < ScratchTestConstants.ALLOC_LIMIT_BYTES
