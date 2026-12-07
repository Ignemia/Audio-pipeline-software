"""M10 S2: ParameterSmoother.m_advance closed-form multi-sample step."""

from typing import Any

import numpy as np

from src.dsp_math import ParameterSmoother
from tests.support.m10_hpf_test_constants import M10HpfTestConstants as K
from tests.support.milestone_plan_loader import MilestonePlanLoader


class TestParameterSmootherAdvance:
    """T-SMO-01..02."""

    def test_t_smo_01_advance_matches_per_sample_ramp_endpoint(self) -> None:
        """T-SMO-01: m_advance(n) lands on the same value as the n-th sample of m_fill_ramp."""
        try:
            MilestonePlanLoader.s_RequireMethod(K.MILESTONE, ParameterSmoother, "m_advance")
            start, target = np.log2(300.0), np.log2(20.0)
            a: Any = ParameterSmoother(start, K.FS, K.SMOOTH_TAU_MS)
            b = ParameterSmoother(start, K.FS, K.SMOOTH_TAU_MS)
            a.m_set_target(target)
            b.m_set_target(target)
            ramp = np.zeros(K.SUB_BLOCK * 4, dtype=np.float32)
            b.m_fill_ramp(ramp, ramp.shape[0])
            got = 0.0
            for _ in range(4):
                got = a.m_advance(K.SUB_BLOCK)
            assert abs(got - b.m_get_current()) <= K.ADVANCE_TOL * max(1.0, abs(target))
            assert min(start, target) <= got <= max(start, target)
        except Exception:
            raise
        finally:
            pass

    def test_t_smo_02_advance_snaps_and_is_idempotent_at_target(self) -> None:
        """T-SMO-02: after many time constants m_advance returns exactly the target."""
        try:
            MilestonePlanLoader.s_RequireMethod(K.MILESTONE, ParameterSmoother, "m_advance")
            s: Any = ParameterSmoother(1.0, K.FS, K.SMOOTH_TAU_MS)
            s.m_set_target(2.0)
            s.m_advance(K.FS)
            assert s.m_get_current() == 2.0
            assert s.m_advance(K.SUB_BLOCK) == 2.0
            assert s.m_advance(0) == 2.0
        except Exception:
            raise
        finally:
            pass
