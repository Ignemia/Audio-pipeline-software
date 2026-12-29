"""SoftStartGlide: as quick as one smoother, but it leaves the old value gently (NEW-60)."""

import numpy as np
import pytest

from src.dsp_math import SoftStartGlide

SMOOTH_MS = 5.0
RATE = 48000


class TestSoftStartGlide:
    """Steps in dB, as the make-up gain of the compressor makes them."""

    @staticmethod
    def c_Ramp(glide: SoftStartGlide, count: int, block: int) -> np.ndarray:
        """Return count values, written block by block."""
        try:
            ramp = np.zeros(count, dtype=np.float64)
            for start in range(0, count, block):
                part = ramp[start : start + block]
                assert glide.m_fill_ramp(part, part.shape[0])
            return ramp
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", [16000, 44100, 192000])
    @pytest.mark.parametrize("step_db", [-36.0, 0.5])
    def test_a_step_arrives_in_the_smoothing_time(self, rate: int, step_db: float) -> None:
        """63 % after smooth_ms whatever the size and the rate, no overshoot, exact at the end."""
        try:
            glide = SoftStartGlide(0.0, rate, SMOOTH_MS)
            assert glide.m_set_target(step_db)
            share = self.c_Ramp(glide, rate // 10, 256) / step_db
            arrived_ms = 1000.0 * int(np.argmax(share >= 1.0 - np.exp(-1.0))) / rate
            assert arrived_ms == pytest.approx(SMOOTH_MS, abs=3000.0 / rate)  # three samples
            assert np.all(np.diff(share) >= -1e-9)
            assert glide.m_is_settled()
            assert np.all(self.c_Ramp(glide, 64, 64) == step_db)
        except Exception:
            raise
        finally:
            pass

    def test_a_new_target_never_makes_a_kink(self) -> None:
        """The slope changes little from sample to sample, also when a glide turns around."""
        try:
            glide = SoftStartGlide(0.0, RATE, SMOOTH_MS)
            parts = [np.zeros(1)]
            for target in (24.0, -12.0, 24.0):
                assert glide.m_set_target(target)
                parts.append(self.c_Ramp(glide, 200, 64))
            one_smoother_kink = 36.0 / (SMOOTH_MS * RATE / 1000.0)
            assert np.max(np.abs(np.diff(np.concatenate(parts), 2))) < 0.1 * one_smoother_kink
        except Exception:
            raise
        finally:
            pass

    def test_a_new_time_goes_on_from_the_present_value_and_zero_jumps(self) -> None:
        """Another smoothing time in the middle of a glide makes no step; 0 ms is at once."""
        try:
            glide = SoftStartGlide(0.0, RATE, SMOOTH_MS)
            assert glide.m_set_target(1.0)
            before = self.c_Ramp(glide, 200, 64)
            assert glide.m_configure(RATE, 2.0 * SMOOTH_MS)
            after = self.c_Ramp(glide, 200, 64)
            assert 0.3 < before[-1] < after[0] < before[-1] + 0.01
            assert glide.m_configure(RATE, 0.0)
            assert np.all(self.c_Ramp(glide, 64, 64) == 1.0)
            assert glide.m_set_target(-1.0)
            assert np.all(self.c_Ramp(glide, 64, 64) == -1.0)
            assert glide.m_configure(RATE, SMOOTH_MS)
            assert glide.m_set_target(1.0)
            assert -1.0 < self.c_Ramp(glide, 64, 64)[-1] < 1.0
            assert not glide.m_configure(RATE, -1.0)
        except Exception:
            raise
        finally:
            pass

    def test_the_block_size_changes_nothing(self) -> None:
        """One long block and many short ones give the same glide."""
        try:
            ramps = []
            for block in (7, 1000):
                glide = SoftStartGlide(3.0, RATE, SMOOTH_MS)
                assert glide.m_set_target(-9.0)
                ramps.append(self.c_Ramp(glide, 1000, block))
            np.testing.assert_allclose(ramps[0], ramps[1], rtol=0.0, atol=1e-9)
        except Exception:
            raise
        finally:
            pass
