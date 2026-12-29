"""Only peaks that are close in time may agree on an echo delay (QUALITY-NODES-A-13)."""

import numpy as np
import pytest

from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.bulk_delay_estimator import BulkDelayEstimator
from src.dsp_nodes.aec.gcc_phat_search import GccPhatSearch

BLOCK = AecConstants.PBFDAF_BLOCK_SIZE
INTERVAL = AecConstants.CORR_UPDATE_INTERVAL_BLOCKS
LAG = 2000
STRONG = AecConstants.CORR_RELOCK_MIN_PSR + 1.0


class TestBulkDelayStreak:
    """The correlator is scripted: each entry is the outcome of one evaluation."""

    @staticmethod
    def s_Push(
        estimator: BulkDelayEstimator, ref: np.ndarray, mic: np.ndarray, out: np.ndarray
    ) -> int:
        """One block in automatic mode: speaker playing, nothing cancelled yet, no double talk."""
        try:
            estimator.m_push_history(ref, mic)
            estimator.m_track_delay(
                ref,
                current_erle_db=0.0,
                tail_samples=0,
                dtd_active=False,
                has_ref=True,
                divergence_resets=0,
            )
            return estimator.m_align(ref, out)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Run(monkeypatch: pytest.MonkeyPatch, outcomes: list[object]) -> bool:
        """Feed the estimator until every outcome is used; True when it locked."""
        try:
            results = iter(outcomes)
            monkeypatch.setattr(GccPhatSearch, "m_get_peak", lambda _: next(results))
            estimator = BulkDelayEstimator()
            block = np.full(BLOCK, 0.1, dtype=np.float32)
            out = np.zeros(BLOCK, dtype=np.float32)
            for _ in range((len(outcomes) + 1) * INTERVAL - 1):  # the last search ends later
                TestBulkDelayStreak.s_Push(estimator, block, block, out)
            return estimator.m_is_locked()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("miss", [None, (LAG, 1.0)])
    def test_chance_hits_far_apart_do_not_lock(
        self, monkeypatch: pytest.MonkeyPatch, miss: object
    ) -> None:
        """Two equal peaks with a long stretch without a peak between them are not a streak."""
        try:
            gap = [miss] * (AecConstants.CORR_STREAK_MAX_MISSED + 1)
            assert not self.s_Run(monkeypatch, [(LAG, STRONG), *gap, (LAG, STRONG)])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("miss", [None, (LAG, 1.0)])
    def test_weak_echo_with_short_dropouts_still_locks(
        self, monkeypatch: pytest.MonkeyPatch, miss: object
    ) -> None:
        """A real echo that misses some evaluations still locks."""
        try:
            gap = [miss] * AecConstants.CORR_STREAK_MAX_MISSED
            assert self.s_Run(monkeypatch, [(LAG, STRONG), *gap, (LAG, STRONG)])
        except Exception:
            raise
        finally:
            pass

    def test_weak_echo_in_noise_locks_with_the_real_correlator(self) -> None:
        """An echo 14 dB under the microphone noise is found at its delay."""
        try:
            rng = np.random.default_rng(7)
            ref = (0.2 * rng.standard_normal(3 * 48000)).astype(np.float32)
            mic = (0.2 * rng.standard_normal(ref.shape[0])).astype(np.float32)
            mic[LAG:] += 0.2 * ref[:-LAG]
            estimator = BulkDelayEstimator()
            out = np.zeros(BLOCK, dtype=np.float32)
            for start in range(0, ref.shape[0] - BLOCK, BLOCK):
                stop = start + BLOCK
                self.s_Push(estimator, ref[start:stop], mic[start:stop], out)
            assert estimator.m_is_locked()
            expected = LAG - AecConstants.CORR_PRE_MARGIN_SAMPLES
            assert any(  # the last block that came out is the speaker sound of expected ago
                np.array_equal(out, ref[start - delay : start - delay + BLOCK])
                for delay in range(expected - 1, expected + 2)
            )
        except Exception:
            raise
        finally:
            pass
