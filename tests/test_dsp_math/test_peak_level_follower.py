"""Unit tests for PeakLevelFollower."""

import numpy as np
import pytest

from src.dsp_math import PeakLevelFollower


class TestPeakLevelFollower:
    """A level that rises at once and falls by a fixed number of dB per second."""

    FLOOR_DB: float = -120.0
    SAMPLE_RATE: int = 1000
    FALL_DB_PER_S: float = 500.0  # 0.5 dB per sample

    def __m_make(self, capacity: int = 64) -> PeakLevelFollower:
        """Return a configured follower at its floor."""
        try:
            follower = PeakLevelFollower(capacity, self.FLOOR_DB)
            assert follower.m_configure(self.FALL_DB_PER_S, self.SAMPLE_RATE)
            return follower
        except Exception:
            raise
        finally:
            pass

    def test_rises_at_once_and_falls_slowly(self) -> None:
        """Every peak is taken over at once; below it the level falls in a straight line."""
        try:
            levels = np.array([-120.0, -10.0, -90.0, -90.0, -10.2, -90.0], dtype=np.float32)
            assert self.__m_make().m_follow(levels)
            np.testing.assert_allclose(levels, [-120.0, -10.0, -10.5, -11.0, -10.2, -10.7], 1e-6)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [1, 7, 64, 500])
    def test_blocks_of_any_size_give_the_level_of_the_plain_rule(self, block: int) -> None:
        """y[n] = max(x[n], y[n - 1] - fall), also across blocks and above the capacity."""
        try:
            levels = np.random.default_rng(5).uniform(-90.0, 0.0, 1000).astype(np.float32)
            expected: list[float] = []
            level_db = self.FLOOR_DB
            for value in levels.tolist():
                level_db = max(value, level_db - 0.5)
                expected.append(level_db)
            follower = self.__m_make()
            for start in range(0, levels.shape[0], block):
                assert follower.m_follow(levels[start : start + block])
            np.testing.assert_allclose(levels, expected, atol=1e-4)
        except Exception:
            raise
        finally:
            pass

    def test_reset_forgets_and_hold_level_goes_on_from_a_level(self) -> None:
        """After a reset nothing is left of a peak; a handed-over level falls like a peak."""
        try:
            follower = self.__m_make()
            assert follower.m_follow(np.zeros(4, dtype=np.float32))
            assert follower.m_reset()
            quiet = np.full(2, -100.0, dtype=np.float32)
            assert follower.m_follow(quiet)
            np.testing.assert_allclose(quiet, -100.0)
            assert follower.m_hold_level(-20.0)
            assert follower.m_follow(quiet)
            np.testing.assert_allclose(quiet, [-20.5, -21.0])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("fall", "rate"), [(0.0, 48000), (-1.0, 48000), (float("nan"), 48000), (100.0, 0)]
    )
    def test_refuses_a_fall_that_is_none(self, fall: float, rate: int) -> None:
        """A level that would never fall, or a rate of zero, is refused."""
        try:
            assert not PeakLevelFollower(8, self.FLOOR_DB).m_configure(fall, rate)
        except Exception:
            raise
        finally:
            pass
