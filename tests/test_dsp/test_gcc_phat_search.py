"""The delay search of the echo canceller is spread over several hops."""

import numpy as np
import pytest

from src.dsp_math import FftEngine
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.bulk_delay_estimator import BulkDelayEstimator
from src.dsp_nodes.aec.gcc_phat_search import GccPhatSearch

BLOCK = AecConstants.PBFDAF_BLOCK_SIZE
LAG = 2000


class TestGccPhatSearch:
    """Load per hop, and what happens to a search that is still running."""

    @staticmethod
    def s_Signals(seconds: int = 1) -> tuple[np.ndarray, np.ndarray]:
        """Return speaker noise and its echo after LAG samples."""
        try:
            rng = np.random.default_rng(5)
            speaker = (0.2 * rng.standard_normal(seconds * 48000)).astype(np.float32)
            microphone = np.zeros_like(speaker)
            microphone[LAG:] = 0.5 * speaker[:-LAG]
            return speaker, microphone
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Track(estimator: BulkDelayEstimator, speaker: np.ndarray, mic: np.ndarray) -> bool:
        """Send one hop in automatic mode; True on the hop that ends a search."""
        try:
            estimator.m_push_history(speaker, mic)
            return estimator.m_track_delay(speaker, 0.0, 6144, False, True, 0)
        except Exception:
            raise
        finally:
            pass

    def test_no_hop_transforms_more_than_once(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Three transforms of 32768 points in one hop are a load peak; all three still run."""
        try:
            calls: list[int] = []
            for name in ("s_Rfft", "s_Irfft"):
                original = getattr(FftEngine, name)

                def counted(*args: object, original=original, **kwargs: object) -> np.ndarray:
                    """Count the transform and run it."""
                    calls.append(1)
                    return original(*args, **kwargs)

                monkeypatch.setattr(FftEngine, name, counted)
            speaker, mic = self.s_Signals()
            estimator = BulkDelayEstimator()
            per_hop: list[int] = []
            for start in range(0, 40 * BLOCK, BLOCK):
                calls.clear()
                self.s_Track(estimator, speaker[start : start + BLOCK], mic[start : start + BLOCK])
                per_hop.append(len(calls))
            assert max(per_hop) == 1
            assert sum(per_hop) == 2 * 3
        except Exception:
            raise
        finally:
            pass

    def test_later_sound_does_not_change_a_running_search(self) -> None:
        """The search works on the sound of its start."""
        try:
            window = AecConstants.CORR_WINDOW_SAMPLES
            speaker, mic = (signal[:window].copy() for signal in self.s_Signals())
            search = GccPhatSearch()
            assert search.m_start(speaker, mic, AecConstants.DEFAULT_MAX_DELAY_SAMPLES)
            speaker.fill(0.0)
            mic.fill(0.0)
            hops = 1
            while not search.m_advance():
                hops += 1
            assert hops < AecConstants.CORR_UPDATE_INTERVAL_BLOCKS
            peak = search.m_get_peak()
            assert peak is not None
            assert peak[0] == LAG
            assert peak[1] > AecConstants.CORR_RELOCK_MIN_PSR
            assert not search.m_advance()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("change", ["history", "manual"])
    def test_a_cleared_history_or_a_set_delay_drops_the_running_search(self, change: str) -> None:
        """A result from before the change would count for the time after it."""
        try:
            speaker, mic = self.s_Signals()
            estimator = BulkDelayEstimator()
            for start in range(0, (AecConstants.CORR_UPDATE_INTERVAL_BLOCKS + 1) * BLOCK, BLOCK):
                stop = start + BLOCK
                assert not self.s_Track(estimator, speaker[start:stop], mic[start:stop])
            if change == "history":
                assert estimator.m_clear_history()
            else:
                estimator.m_set_manual_delay(10.0, 0)
            ended = [
                self.s_Track(estimator, speaker[:BLOCK], mic[:BLOCK])
                for _ in range(AecConstants.CORR_UPDATE_INTERVAL_BLOCKS // 2)
            ]
            assert not any(ended)
        except Exception:
            raise
        finally:
            pass
