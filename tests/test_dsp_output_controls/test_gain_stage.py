"""Unit tests for GainStage validation, polarity, smoothing, and reset (refactor stage S4.1)."""

import math
from collections.abc import Callable

import numpy as np
import pytest

from src.dsp_core import StatusCode
from src.dsp_output_controls import GainStage, ILevelStage, LevelStageConstants
from tests.support.stage_test_constants import StageTestConstants
from tests.test_dsp_output_controls.utils import Stage_Make_Gain


class TestGainStage:
    """Gain, polarity, validation, smoothing."""

    @staticmethod
    def c_Gains(stage: GainStage, blocks: int, block: int = StageTestConstants.BLOCK) -> np.ndarray:
        """Return the gain of every sample over the next blocks: the output for an input of 1."""
        try:
            gains = np.ones(blocks * block, dtype=np.float32)
            for start in range(0, gains.shape[0], block):
                assert stage.m_process_inplace(gains[start : start + block], block) is True
            return gains
        except Exception:
            raise
        finally:
            pass

    def test_is_a_level_stage_and_validates_range(self) -> None:
        """Verify GainStage satisfies ILevelStage and rejects invalid gain types/bounds."""
        try:
            stage = Stage_Make_Gain()
            assert isinstance(stage, ILevelStage)
            for bad in (True, "6", float("nan"), float("inf"), 99.0, -99.0):
                res = stage.m_set_gain_db(bad)
                assert res.m_is_err() and res.m_get_code() == StatusCode.INVALID_PARAMETER
                assert res.m_get_message() == StageTestConstants.MSG_GAIN
            assert (
                stage.m_set_gain_db(StageTestConstants.SIX_DB).m_get_data()
                == StageTestConstants.SIX_DB
            )
        except Exception:
            raise
        finally:
            pass

    def test_instant_gain_with_zero_smoothing_and_invert(self) -> None:
        """Verify zero-smoothed gain scaling and polarity inversion."""
        try:
            stage = Stage_Make_Gain(smooth_ms=0.0)
            stage.m_set_gain_db(StageTestConstants.SIX_DB)
            buf = np.full(StageTestConstants.BLOCK, 0.25, dtype=np.float32)
            assert stage.m_process_inplace(buf, StageTestConstants.BLOCK) is True
            np.testing.assert_allclose(
                buf, 0.25 * 10.0 ** (StageTestConstants.SIX_DB / 20.0), rtol=1e-5
            )
            stage.m_set_invert(True)
            buf2 = np.full(StageTestConstants.BLOCK, 0.25, dtype=np.float32)
            stage.m_process_inplace(buf2, StageTestConstants.BLOCK)
            np.testing.assert_allclose(buf2, -buf, rtol=1e-5)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("smooth_ms", [StageTestConstants.SMOOTH_MS, 20.0])
    @pytest.mark.parametrize(
        ("change", "target"),
        [
            (lambda stage: stage.m_set_gain_db(-StageTestConstants.SIX_DB).m_is_ok(), 0.5),
            (lambda stage: stage.m_set_gain_db(StageTestConstants.SIX_DB).m_is_ok(), 2.0),
            (lambda stage: stage.m_set_invert(True), -1.0),
        ],
        ids=["down", "up", "polarity"],
    )
    def test_a_change_while_sound_runs_glides(
        self, change: Callable[[GainStage], bool], target: float, smooth_ms: float
    ) -> None:
        """No step anywhere, also not between blocks, and 63 % of the way after smooth_ms."""
        try:
            stage = Stage_Make_Gain(smooth_ms=smooth_ms)
            assert np.all(self.c_Gains(stage, 1) == 1.0)
            assert change(stage)
            time_constant = StageTestConstants.RATE * smooth_ms / 1000.0
            gains = self.c_Gains(stage, 8 * round(time_constant) // StageTestConstants.BLOCK)
            way = abs(target - 1.0)
            steps = np.abs(np.diff(gains, prepend=1.0))
            assert np.max(steps) <= 1.01 * way / time_constant
            assert np.all(np.diff(np.abs(gains - target)) <= 1e-6)
            left = abs(gains[round(time_constant) - 1] - target) / way
            assert left == pytest.approx(math.exp(-1.0), rel=0.02)
            assert gains[-1] == pytest.approx(target, abs=2e-3)
        except Exception:
            raise
        finally:
            pass

    def test_identity_defaults_reset_and_finite_edges(self) -> None:
        """Verify identity detection, restore defaults, reset, and finite edge handling."""
        try:
            stage = Stage_Make_Gain()
            assert (
                stage.m_is_identity()
                and stage.m_get_gain_db() == 0.0
                and not stage.m_get_invert()
            )
            stage.m_set_gain_db(StageTestConstants.SIX_DB)
            stage.m_set_invert(True)
            assert not stage.m_is_identity()
            stage.m_restore_defaults()
            assert stage.m_is_identity()
            for edge in (
                np.zeros(StageTestConstants.BLOCK, np.float32),
                np.full(StageTestConstants.BLOCK, 1.0, np.float32),
            ):
                buf = edge.copy()
                stage.m_process_inplace(buf, StageTestConstants.BLOCK)
                assert buf.dtype == np.float32
                np.testing.assert_array_equal(buf, edge)
            assert stage.m_reset() is True and stage.m_configure(StageTestConstants.RATE) is True
        except Exception:
            raise
        finally:
            pass

    def test_smooth_validation(self) -> None:
        """Verify smoothing time rejects out-of-range durations."""
        try:
            stage = Stage_Make_Gain()
            assert stage.m_set_smooth_ms(StageTestConstants.MAX_SMOOTH_MS + 1.0).m_is_err()
            assert (
                stage.m_set_smooth_ms(StageTestConstants.MAX_SMOOTH_MS).m_get_data()
                == StageTestConstants.MAX_SMOOTH_MS
            )
            assert stage.m_get_smooth_ms() == StageTestConstants.MAX_SMOOTH_MS
        except Exception:
            raise
        finally:
            pass

    def test_grows_ramp_for_large_blocks(self) -> None:
        """Verify internal ramp grows cleanly for blocks exceeding initial capacity."""
        try:
            stage = Stage_Make_Gain(smooth_ms=0.0)
            big = LevelStageConstants.INITIAL_RAMP_CAPACITY * 2
            buf = np.ones(big, dtype=np.float32)
            stage.m_set_gain_db(StageTestConstants.SIX_DB)
            assert stage.m_process_inplace(buf, big) is True
            np.testing.assert_allclose(
                buf, 10.0 ** (StageTestConstants.SIX_DB / 20.0), rtol=1e-5
            )
        except Exception:
            raise
        finally:
            pass

    def test_a_glide_in_one_large_block_equals_small_blocks(self) -> None:
        """The gain is right in every sample, also behind the start capacity of the ramp."""
        try:
            blocks = 2 * LevelStageConstants.INITIAL_RAMP_CAPACITY // StageTestConstants.BLOCK
            glides: list[np.ndarray] = []
            for count, block in (
                (blocks, StageTestConstants.BLOCK),
                (1, blocks * StageTestConstants.BLOCK),
            ):
                stage = Stage_Make_Gain(smooth_ms=StageTestConstants.MAX_SMOOTH_MS)
                self.c_Gains(stage, 1)
                assert stage.m_set_gain_db(-StageTestConstants.MAX_DB).m_is_ok()
                glides.append(self.c_Gains(stage, count, block))
            np.testing.assert_allclose(glides[0], glides[1], atol=1e-6)
            assert glides[0][0] > 0.99 and glides[0][-1] < 0.07
        except Exception:
            raise
        finally:
            pass
