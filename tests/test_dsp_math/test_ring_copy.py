"""The two-piece copy around the end of a ring."""

import numpy as np
import pytest

from src.dsp_math import RingCopy


class TestRingCopy:
    """Copies that fit and copies that wrap."""

    @pytest.mark.parametrize("start,count", [(0, 8), (2, 3), (5, 3), (6, 5), (7, 8), (3, 0)])
    def test_copy_in_and_out_wrap_around_the_end(self, start: int, count: int) -> None:
        """Sample i of the source sits at (start + i) modulo the ring length."""
        try:
            ring = np.full(8, -1.0, np.float32)
            src = np.arange(10, dtype=np.float32)
            out = np.full(10, -2.0, np.float32)
            assert RingCopy.s_CopyIn(ring, start, src, count) == count
            assert RingCopy.s_CopyOut(ring, start, out, count) == count
            expected = np.full(8, -1.0, np.float32)
            expected[[(start + i) % 8 for i in range(count)]] = src[:count]
            np.testing.assert_array_equal(ring, expected)
            np.testing.assert_array_equal(out[:count], src[:count])
            np.testing.assert_array_equal(out[count:], -2.0)
        except Exception:
            raise
        finally:
            pass
