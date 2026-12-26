"""RTA-R4: instant rise and a fall of 35 dB per second."""

import numpy as np

from src.dsp_math import DecayBallistics
from src.visualizer.spectrum_constants import SpectrumConstants

FLOOR_DB = -120.0


class TestDecayBallistics:
    """The displayed levels, driven with explicit elapsed times."""

    @staticmethod
    def c_Ballistics(bands: int = 3) -> DecayBallistics:
        """Ballistics with the fall rate of the live spectrum."""
        try:
            return DecayBallistics(bands, SpectrumConstants.FALL_DB_PER_S, FLOOR_DB)
        except Exception:
            raise
        finally:
            pass

    def test_r4_rises_at_once(self) -> None:
        """A louder level shows in the same update, even with no time passed."""
        try:
            ballistics = self.c_Ballistics()
            assert np.array_equal(ballistics.m_update(np.full(3, -60.0), 0.0), np.full(3, -60.0))
            assert np.array_equal(ballistics.m_update(np.full(3, 0.0), 1 / 30), np.zeros(3))
        except Exception:
            raise
        finally:
            pass

    def test_r4_falls_35_db_per_second(self) -> None:
        """35 +-2 dB/s whatever the frame rate."""
        try:
            for frame_s in (1 / 10, 1 / 30, 1 / 120):
                ballistics = self.c_Ballistics()
                ballistics.m_update(np.zeros(3), frame_s)
                shown = np.zeros(3)
                for _ in range(round(2.0 / frame_s)):
                    shown = ballistics.m_update(np.full(3, FLOOR_DB), frame_s)
                rate = -shown / 2.0
                assert np.all(np.abs(rate - 35.0) <= 2.0)
        except Exception:
            raise
        finally:
            pass

    def test_never_below_the_floor_and_negative_time_is_ignored(self) -> None:
        """The fall ends at the floor; a clock that steps back does not lift the levels."""
        try:
            ballistics = self.c_Ballistics()
            ballistics.m_update(np.full(3, -20.0), 0.0)
            assert np.all(ballistics.m_update(np.full(3, FLOOR_DB), -5.0) == -20.0)
            assert np.all(ballistics.m_update(np.full(3, -500.0), 60.0) == FLOOR_DB)
        except Exception:
            raise
        finally:
            pass

    def test_nan_does_not_stick(self) -> None:
        """A NaN level only lets its band fall; the next number shows again."""
        try:
            ballistics = self.c_Ballistics()
            ballistics.m_update(np.full(3, -10.0), 0.0)
            shown = ballistics.m_update(np.asarray([np.nan, -5.0, np.nan]), 0.1)
            assert np.allclose(shown, [-13.5, -5.0, -13.5])
            assert np.allclose(ballistics.m_update(np.full(3, -1.0), 0.1), -1.0)
        except Exception:
            raise
        finally:
            pass

    def test_returns_a_copy_and_reset_clears(self) -> None:
        """Changing the result changes nothing inside; m_reset goes back to the floor."""
        try:
            ballistics = self.c_Ballistics()
            first = ballistics.m_update(np.full(3, -30.0), 0.0)
            first.fill(99.0)
            second = ballistics.m_update(np.full(3, FLOOR_DB), 0.0)
            assert np.all(second == -30.0) and second is not first
            assert ballistics.m_reset()
            assert np.all(ballistics.m_update(np.full(3, FLOOR_DB), 0.0) == FLOOR_DB)
        except Exception:
            raise
        finally:
            pass
