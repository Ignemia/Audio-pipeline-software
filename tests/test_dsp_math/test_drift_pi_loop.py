"""DriftPiLoop: the control law shared by both clock-drift controllers."""

from src.dsp_math import DriftPiLoop


class TestDriftPiLoop:
    """Direction, limit, fast start and reset of the loop."""

    def test_fast_start_corrects_more_than_the_steady_loop(self) -> None:
        """The same error gives a larger correction before fast_start_s than after it."""
        try:
            fast = DriftPiLoop(48000, 2.0).m_update(20.0, 0.01, elapsed_s=1.9)
            steady = DriftPiLoop(48000, 2.0).m_update(20.0, 0.01, elapsed_s=2.0)
            assert fast > steady > 1.0
        except Exception:
            raise
        finally:
            pass

    def test_correction_is_limited_and_reset_forgets_the_drift(self) -> None:
        """A huge error stops at the ratio limit; the learned drift is kept until the reset."""
        try:
            loop = DriftPiLoop(48000, 2.0)
            for _ in range(2000):
                ratio = loop.m_update(-1e6, 0.01, elapsed_s=0.0)
            assert ratio == 0.995
            assert loop.m_get_hold_ratio() == 0.995
            assert loop.m_get_drift_ppm() == -5000.0
            assert loop.m_reset()
            assert loop.m_get_hold_ratio() == 1.0
        except Exception:
            raise
        finally:
            pass
