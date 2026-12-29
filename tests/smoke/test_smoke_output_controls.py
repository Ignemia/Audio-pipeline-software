"""Smoke tests for dsp_output_controls on real vocal audio."""

import math

import numpy as np
import pytest

from src.dsp_math import DspUnitConverter
from src.dsp_output_controls import (
    CeilingCap,
    GainStage,
    GainStageConfig,
    HeadroomMeter,
    SafetyLimiter,
)
from tests.smoke.smoke_constants import SmokeConstants
from tests.smoke.smoke_signals import SmokeSignals

pytestmark = pytest.mark.smoke


class TestSmokeOutputControls:
    """Level stages on real audio."""

    def test_gain_cap_headroom_chain(self) -> None:
        """Verify GainStage, CeilingCap, and HeadroomMeter chain stays finite and bounded."""
        try:
            clip = SmokeSignals.s_Vocal().copy()
            gain = GainStage(
                SmokeConstants.RATE,
                GainStageConfig(
                    -24.0,
                    24.0,
                    SmokeConstants.SMOOTH_MS,
                    SmokeConstants.MAX_SMOOTH_MS,
                    SmokeConstants.MESSAGE,
                    SmokeConstants.MESSAGE,
                ),
            )
            cap = CeilingCap(SmokeConstants.RATE, SmokeConstants.SMOOTH_MS, SmokeConstants.MESSAGE)
            gain.m_set_gain_db(SmokeConstants.GAIN_DB)
            cap.m_set_cap_db(SmokeConstants.CAP_DB)
            for idx in range(0, clip.shape[0], SmokeConstants.BLOCK):
                blk = clip[idx : idx + SmokeConstants.BLOCK]
                gain.m_process_inplace(blk, blk.shape[0])
                cap.m_process_inplace(blk, blk.shape[0])
            assert np.isfinite(clip).all()
            assert (
                float(np.max(np.abs(clip)))
                <= DspUnitConverter.s_DbToLinear(SmokeConstants.CAP_DB) + 1e-3
            )
            assert math.isfinite(HeadroomMeter.s_HeadroomDb(clip, clip.shape[0]))
        except Exception:
            raise
        finally:
            pass

    def test_safety_limiter_on_boosted_vocal(self) -> None:
        """Verify SafetyLimiter keeps boosted vocal true-peak below ceiling."""
        try:
            clip = (SmokeSignals.s_Vocal().copy() * DspUnitConverter.s_DbToLinear(18.0)).astype(
                np.float32
            )
            ceiling = DspUnitConverter.s_DbToLinear(SmokeConstants.LIMITER_CEILING_DB)
            assert float(np.max(np.abs(clip))) > ceiling
            limiter = SafetyLimiter(
                sample_rate=SmokeConstants.RATE, ceiling_db=SmokeConstants.LIMITER_CEILING_DB
            )
            for idx in range(0, clip.shape[0], SmokeConstants.BLOCK):
                blk = clip[idx : idx + SmokeConstants.BLOCK]
                assert limiter.m_process_inplace(blk, blk.shape[0]) is True
            assert np.isfinite(clip).all()
            assert float(np.max(np.abs(clip))) <= ceiling + SmokeConstants.LIMITER_PEAK_TOL
            assert limiter.m_get_last_output_true_peak_dbtp() <= -1.0 + 0.05
        except Exception:
            raise
        finally:
            pass
