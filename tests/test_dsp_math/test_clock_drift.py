"""25-second clock-drift soak tests for ClockDriftController."""

import pytest

from src.dsp_math import ClockDriftController
from tests.test_dsp_math.utils import Clock_Run_Drift_Soak


class TestClockDriftController:
    """Verifies Adriaensen (2012) sawtooth-free PI controller across +-500 ppm clock skew."""

    def test_converges_cleanly_across_negative_and_positive_crystal_skews(self) -> None:
        """Verify zero underruns/skips and accurate ppm tracking across crystal skews."""
        try:
            for true_ppm in (0.0, 50.0, -50.0, 200.0, -200.0, 500.0, -500.0):
                ur, sk, tracked_ppm, mean_fill_err_ms, _ = Clock_Run_Drift_Soak(true_ppm)
                assert ur == 0, f"Unexpected underrun at {true_ppm} ppm"
                assert sk == 0, f"Unexpected skip at {true_ppm} ppm"
                assert abs(tracked_ppm - true_ppm) < 12.0, (
                    f"Expected ~{true_ppm} ppm, tracked {tracked_ppm:.2f} ppm"
                )
                assert abs(mean_fill_err_ms) < 0.25
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("src_sr", "dst_sr"), [(44100, 48000), (48000, 44100)])
    def test_tracks_drift_between_different_rates(self, src_sr: int, dst_sr: int) -> None:
        """Speaker and engine at different rates: no underrun or skip, drift still found."""
        try:
            ur, sk, tracked_ppm, mean_fill_err_ms, _ = Clock_Run_Drift_Soak(
                200.0, src_sr=src_sr, dst_sr=dst_sr
            )
            assert (ur, sk) == (0, 0)
            assert abs(tracked_ppm - 200.0) < 12.0, tracked_ppm
            assert abs(mean_fill_err_ms) < 0.25, mean_fill_err_ms
        except Exception:
            raise
        finally:
            pass

    def test_recovers_after_the_producer_stalls(self) -> None:
        """A 200 ms gap underruns, then the loop primes again and tracks as before."""
        try:
            ur, sk, tracked_ppm, mean_fill_err_ms, last_underrun_s = Clock_Run_Drift_Soak(
                200.0, stall_s=(5.0, 5.2)
            )
            assert ur >= 1
            assert 5.0 <= last_underrun_s < 5.3, last_underrun_s
            assert sk == 0
            # The gap restarts the period estimate, so the mean is still settling.
            assert abs(tracked_ppm - 200.0) < 25.0, tracked_ppm
            assert abs(mean_fill_err_ms) < 0.25, mean_fill_err_ms
        except Exception:
            raise
        finally:
            pass

    def test_invalid_sample_rate_returns_error_result(self) -> None:
        """Verify out-of-range sample rates fail configuration cleanly."""
        try:
            ctrl = ClockDriftController()
            res = ctrl.m_configure(
                src_rate=1000, dst_rate=48000, unit_frames=128, packet_frames=480
            )
            assert res.m_is_err() is True
        except Exception:
            raise
        finally:
            pass
