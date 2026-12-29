"""SoftKneeGainComputer results do not depend on what the caller's work arrays held."""

import numpy as np
import pytest

from src.dsp_math import SoftKneeCurve
from src.dsp_nodes.compressor import SoftKneeGainComputer
from tests.support.review_fix_constants import ReviewFixConstants


class TestSoftKneeScratch:
    """Reused caller-owned scratch/mask give the same bits as fresh ones."""

    @pytest.mark.parametrize("knee_db", [0.0, ReviewFixConstants.GC_KNEE_DB])
    def test_downward_reused_scratch_matches_fresh(self, knee_db: float) -> None:
        """Verify downward GR with dirty work arrays equals the run with clean ones exactly."""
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
                scratch = rng.uniform(size=n + ReviewFixConstants.GC_PAD)
                mask = rng.uniform(size=n + ReviewFixConstants.GC_PAD) > 0.5
                SoftKneeCurve.s_ReductionInto(
                    x,
                    hot,
                    n,
                    ReviewFixConstants.GC_THRESH_DB,
                    ReviewFixConstants.GC_RATIO,
                    knee_db,
                    scratch,
                    mask,
                )
                SoftKneeCurve.s_ReductionInto(
                    x,
                    cold,
                    n,
                    ReviewFixConstants.GC_THRESH_DB,
                    ReviewFixConstants.GC_RATIO,
                    knee_db,
                    np.zeros_like(scratch),
                    np.zeros_like(mask),
                )
                assert np.array_equal(hot, cold)
                assert float(np.min(hot[:n])) >= 0.0
                assert not np.any(hot[n:])
        except Exception:
            raise
        finally:
            pass

    def test_upward_reused_scratch_matches_fresh(self) -> None:
        """Verify upward boost with dirty work arrays equals the run with clean ones exactly."""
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
                    x, hot, n, *args, scratch=rng.uniform(size=n), mask=rng.uniform(size=n) > 0.5
                )
                SoftKneeGainComputer.s_ComputeUpwardBoostInto(
                    x, cold, n, *args, scratch=np.zeros(n), mask=np.zeros(n, dtype=np.bool_)
                )
                assert np.array_equal(hot, cold)
                assert float(np.max(hot)) <= ReviewFixConstants.GC_UP_MAX_DB
        except Exception:
            raise
        finally:
            pass
