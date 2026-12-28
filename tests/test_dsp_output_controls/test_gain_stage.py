"""Unit tests for GainStage validation, polarity, smoothing, and reset (refactor stage S4.1)."""

import numpy as np

from src.dsp_core import StatusCode
from src.dsp_output_controls import ILevelStage, LevelStageConstants
from tests.support.stage_test_constants import StageTestConstants
from tests.test_dsp_output_controls.utils import Stage_Make_Gain


class TestGainStage:
    """Gain, polarity, validation, smoothing."""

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

    def test_smoothing_ramps_after_first_block(self) -> None:
        """Verify gain smoothing produces gradual monotonic gain ramp."""
        try:
            stage = Stage_Make_Gain(smooth_ms=StageTestConstants.SMOOTH_MS)
            warm = np.ones(StageTestConstants.BLOCK, dtype=np.float32)
            stage.m_process_inplace(warm, StageTestConstants.BLOCK)
            stage.m_set_gain_db(-StageTestConstants.MAX_DB)
            buf = np.ones(StageTestConstants.BLOCK, dtype=np.float32)
            stage.m_process_inplace(buf, StageTestConstants.BLOCK)
            assert buf[0] > buf[-1] > 0.0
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
            assert stage.m_is_identity() and not stage.m_has_processed_block()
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
            assert np.isfinite(buf).all()
        except Exception:
            raise
        finally:
            pass
