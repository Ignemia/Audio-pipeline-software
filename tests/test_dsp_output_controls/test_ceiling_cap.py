"""Unit tests for CeilingCap ceiling enforcement, clip counters, and validation."""

import numpy as np
import pytest

from src.dsp_output_controls import LevelStageConstants
from tests.support.stage_test_constants import StageTestConstants
from tests.test_dsp_output_controls.utils import Stage_Make_Cap


class TestCeilingCap:
    """Ceiling, safety limit, counters."""

    def test_clip_and_cap_hit_counts_are_exact(self) -> None:
        """Verify clip and cap counters track hard-clipped and capped samples accurately."""
        try:
            cap = Stage_Make_Cap()
            assert cap.m_set_cap_db(-StageTestConstants.SIX_DB).m_is_ok()
            buf = np.zeros(StageTestConstants.BLOCK, dtype=np.float32)
            buf[:10] = 2.0
            buf[10:30] = 0.8
            assert cap.m_process_inplace(buf, StageTestConstants.BLOCK) is True
            assert cap.m_get_last_clip_hits() == 10
            assert cap.m_get_last_cap_hits() == 30
            assert cap.m_get_total_clipped() == 10
            assert float(np.max(np.abs(buf))) <= 0.5 + 1e-4
            cap.m_process_inplace(
                np.full(StageTestConstants.BLOCK, 3.0, np.float32), StageTestConstants.BLOCK
            )
            assert cap.m_get_total_clipped() == 10 + StageTestConstants.BLOCK
            assert cap.m_reset() is True and cap.m_get_total_clipped() == 0
        except Exception:
            raise
        finally:
            pass

    def test_validation_and_defaults(self) -> None:
        """Verify invalid cap values are rejected and restore_defaults resets cap."""
        try:
            cap = Stage_Make_Cap()
            for bad in (True, "x", float("nan"), 1.0, -40.0):
                res = cap.m_set_cap_db(bad)
                assert res.m_is_err() and res.m_get_message() == StageTestConstants.MSG_CAP
            assert cap.m_get_cap_db() == LevelStageConstants.DEFAULT_CAP_DB
            cap.m_set_cap_db(-12.0)
            cap.m_restore_defaults()
            assert cap.m_get_cap_db() == LevelStageConstants.DEFAULT_CAP_DB
            assert (
                cap.m_set_smooth_ms(10.0) is True
                and cap.m_configure(StageTestConstants.RATE) is True
            )
        except Exception:
            raise
        finally:
            pass

    def test_silence_and_clipping_stay_finite(self) -> None:
        """Verify extreme inputs stay finite and clamped within safety ceiling."""
        try:
            cap = Stage_Make_Cap()
            for edge in (
                np.zeros(StageTestConstants.BLOCK, np.float32),
                np.full(StageTestConstants.BLOCK, StageTestConstants.HUGE, np.float32),
            ):
                buf = edge.copy()
                cap.m_process_inplace(buf, StageTestConstants.BLOCK)
                assert (
                    np.isfinite(buf).all()
                    and float(np.max(np.abs(buf))) <= LevelStageConstants.SAFETY_LIMIT
                )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", [StageTestConstants.RATE, 2 * StageTestConstants.RATE])
    def test_a_cap_changed_while_running_glides_to_its_value(self, rate: int) -> None:
        """With 10 ms smoothing the ceiling moves without a step and no sample is above it."""
        try:
            cap = Stage_Make_Cap()
            assert cap.m_set_smooth_ms(10.0) and cap.m_configure(rate)
            loud = np.full(StageTestConstants.BLOCK, 0.9, dtype=np.float32)
            first = loud.copy()
            assert cap.m_process_inplace(first, StageTestConstants.BLOCK)
            assert cap.m_set_cap_db(-12.0).m_is_ok()
            blocks, hits = [first], 0
            for _ in range(rate // 10 // StageTestConstants.BLOCK):
                buf = loud.copy()
                assert cap.m_process_inplace(buf, StageTestConstants.BLOCK)
                hits += cap.m_get_last_cap_hits()
                blocks.append(buf)
            out = np.concatenate(blocks).astype(np.float64)
            target = 10.0 ** (-12.0 / 20.0)
            steps = np.arange(1, out.shape[0] - StageTestConstants.BLOCK + 1)
            moving = target + (1.0 - target) * np.exp(-steps / (0.010 * rate))
            expected = np.minimum(np.float32(0.9), moving)
            np.testing.assert_allclose(out[StageTestConstants.BLOCK :], expected, atol=1e-6)
            assert float(np.max(np.abs(np.diff(out)))) < 2.0 / (0.010 * rate)
            assert abs(out[-1] - target) < 1e-4
            assert hits == int(np.count_nonzero(np.float32(0.9) > moving.astype(np.float32)))
        except Exception:
            raise
        finally:
            pass
