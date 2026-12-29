"""SmoothedLevelTarget: jump before the first block, glide after it, one smoothing rule."""

import math

import numpy as np
import pytest

from src.dsp_output_controls import CeilingCap, SmoothedLevelTarget

RATE = 48000
BLOCK = 64


class TestSmoothedLevelTarget:
    """One smoothed setting at 48 kHz."""

    @staticmethod
    def c_Ramp(level: SmoothedLevelTarget) -> np.ndarray:
        """Return the next block of values."""
        try:
            ramp = np.zeros(BLOCK, dtype=np.float32)
            assert level.m_fill_ramp(ramp, BLOCK)
            return ramp
        except Exception:
            raise
        finally:
            pass

    def test_jumps_until_sound_has_run_and_again_after_reset(self) -> None:
        """A setting before the first block applies at once, a later one glides."""
        try:
            level = SmoothedLevelTarget(RATE, 1.0, 5.0)
            level.m_set_target(0.5)
            assert np.all(self.c_Ramp(level) == 0.5)
            level.m_set_target(1.0)
            glide = self.c_Ramp(level)
            assert 0.5 < glide[0] < glide[-1] < 1.0
            level.m_reset(0.25)
            level.m_set_target(0.75)
            assert np.all(self.c_Ramp(level) == 0.75)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("smooth_ms", [-1.0, math.nan, math.inf, "5"])
    def test_the_ceiling_cap_refuses_a_nonsense_smoothing_time(self, smooth_ms: float) -> None:
        """The cap checks the time like the gain stage does."""
        try:
            cap = CeilingCap(RATE, 5.0, "bad cap")
            assert cap.m_set_smooth_ms(smooth_ms) is False
            assert cap.m_set_smooth_ms(0.0) is True
        except Exception:
            raise
        finally:
            pass
