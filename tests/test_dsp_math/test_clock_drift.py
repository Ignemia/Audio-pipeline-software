"""30-second clock-drift soak tests for ClockDriftController."""

from src.dsp_math import ClockDriftController
from tests.test_dsp_math.utils import Clock_Run_Drift_Soak


class TestClockDriftController:
    """Verifies Adriaensen (2012) sawtooth-free PI controller across +-500 ppm clock skew."""

    def test_converges_cleanly_across_negative_and_positive_crystal_skews(self) -> None:
        """Verify zero underruns/skips and accurate ppm tracking across crystal skews."""
        try:
            for true_ppm in (0.0, 50.0, -50.0, 200.0, -200.0, 500.0, -500.0):
                ur, sk, tracked_ppm, mean_fill_err_ms = Clock_Run_Drift_Soak(true_ppm)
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
