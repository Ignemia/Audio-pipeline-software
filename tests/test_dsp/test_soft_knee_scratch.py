"""SoftKneeGainComputer zero-alloc scratch path matches the allocating path bit for bit."""

import numpy as np
import pytest

from src.dsp_nodes.compressor import SoftKneeGainComputer
from tests.support.review_fix_constants import ReviewFixConstants


class TestSoftKneeScratch:
    """Caller-owned scratch/mask removes per-block temporaries without changing a bit."""

    @pytest.mark.parametrize("knee_db", [0.0, ReviewFixConstants.GC_KNEE_DB])
    def test_downward_scratch_matches_cold_path(self, knee_db: float) -> None:
        """Verify downward GR with scratch equals the self-allocating path exactly."""
        try:
            rng = np.random.default_rng(ReviewFixConstants.GC_SEED)
            for _ in range(ReviewFixConstants.GC_TRIALS):
                n = int(rng.integers(1, ReviewFixConstants.GC_MAX_N))
                x = rng.uniform(
                    ReviewFixConstants.GC_LOW_DB,
                    ReviewFixConstants.GC_HIGH_DB,
                    n + ReviewFixConstants.GC_PAD,
                )
                hot = np.zeros(n + ReviewFixConstants.GC_PAD)
                cold = np.zeros(n + ReviewFixConstants.GC_PAD)
                scratch = np.zeros(n + ReviewFixConstants.GC_PAD)
                mask = np.zeros(n + ReviewFixConstants.GC_PAD, dtype=np.bool_)
                SoftKneeGainComputer.s_ComputeDownwardGrInto(
                    x,
                    hot,
                    n,
                    ReviewFixConstants.GC_THRESH_DB,
                    ReviewFixConstants.GC_RATIO,
                    knee_db,
                    scratch,
                    mask,
                )
                SoftKneeGainComputer.s_ComputeDownwardGrInto(
                    x,
                    cold,
                    n,
                    ReviewFixConstants.GC_THRESH_DB,
                    ReviewFixConstants.GC_RATIO,
                    knee_db,
                )
                assert np.array_equal(hot, cold)
                assert float(np.min(hot[:n])) >= 0.0
                assert not np.any(hot[n:])
        except Exception:
            raise
        finally:
            pass

    def test_upward_scratch_matches_cold_path(self) -> None:
        """Verify upward boost with scratch equals the self-allocating path exactly."""
        try:
            rng = np.random.default_rng(ReviewFixConstants.GC_SEED)
            for _ in range(ReviewFixConstants.GC_TRIALS):
                n = int(rng.integers(1, ReviewFixConstants.GC_MAX_N))
                x = rng.uniform(ReviewFixConstants.GC_LOW_DB, ReviewFixConstants.GC_HIGH_DB, n)
                hot = np.zeros(n)
                cold = np.zeros(n)
                args = (
                    ReviewFixConstants.GC_UP_MAX_DB,
                    ReviewFixConstants.GC_UP_RATIO,
                    ReviewFixConstants.GC_UP_THRESH_DB,
                )
                SoftKneeGainComputer.s_ComputeUpwardBoostInto(
                    x, hot, n, *args, scratch=np.zeros(n), mask=np.zeros(n, dtype=np.bool_)
                )
                SoftKneeGainComputer.s_ComputeUpwardBoostInto(x, cold, n, *args)
                assert np.array_equal(hot, cold)
                assert float(np.max(hot)) <= ReviewFixConstants.GC_UP_MAX_DB
        except Exception:
            raise
        finally:
            pass
