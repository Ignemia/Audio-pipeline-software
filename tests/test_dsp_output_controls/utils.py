"""Shared builders and signal measurement helpers for dsp_output_controls tests."""

import math
from collections.abc import Callable

import numpy as np

from src.dsp_math import DspUnitConverter, TruePeakOversampler
from src.dsp_output_controls import CeilingCap, GainStage, GainStageConfig, SafetyLimiter
from tests.support.live_geometry_constants import LiveGeometryConstants
from tests.support.stage_test_constants import StageTestConstants


def Stage_Make_Gain(smooth_ms: float = StageTestConstants.SMOOTH_MS) -> GainStage:
    """Create configured GainStage for unit tests."""
    try:
        return GainStage(
            StageTestConstants.RATE,
            GainStageConfig(
                StageTestConstants.MIN_DB,
                StageTestConstants.MAX_DB,
                smooth_ms,
                StageTestConstants.MAX_SMOOTH_MS,
                StageTestConstants.MSG_GAIN,
                StageTestConstants.MSG_SMOOTH,
            ),
        )
    except Exception:
        raise
    finally:
        pass


def Stage_Make_Cap(smooth_ms: float = 0.0) -> CeilingCap:
    """Create configured CeilingCap for unit tests."""
    try:
        return CeilingCap(StageTestConstants.RATE, smooth_ms, StageTestConstants.MSG_CAP)
    except Exception:
        raise
    finally:
        pass


def Limiter_Make_Tone(
    freq_hz: float,
    seconds: float = LiveGeometryConstants.TONE_SECONDS,
) -> np.ndarray:
    """Generate over-full-scale sine excitation for SafetyLimiter tests."""
    try:
        fix = LiveGeometryConstants
        count = int(fix.RATE * seconds)
        t = np.arange(count, dtype=np.float64) / float(fix.RATE)
        amp = DspUnitConverter.s_DbToLinear(fix.TONE_DBFS)
        return (amp * np.sin(2.0 * math.pi * freq_hz * t)).astype(np.float32)
    except Exception:
        raise
    finally:
        pass


def Limiter_True_Peak_Db(sig: np.ndarray) -> float:
    """Measure independent 4x oversampled True-Peak amplitude in dBFS."""
    try:
        fix = LiveGeometryConstants
        probe = TruePeakOversampler()
        peaks = np.zeros(fix.BLOCK, dtype=np.float64)
        worst = 0.0
        for pos in range(0, sig.shape[0], fix.BLOCK):
            cnt = min(fix.BLOCK, sig.shape[0] - pos)
            worst = max(
                worst, probe.m_detect_peaks_into(sig[pos : pos + cnt], peaks[:cnt], cnt)
            )
        return DspUnitConverter.s_LinearToDb(worst, floor_db=-120.0)
    except Exception:
        raise
    finally:
        pass


def Limiter_Run(
    limiter: SafetyLimiter,
    sig: np.ndarray,
    change_at: int,
    change: Callable[[SafetyLimiter], object] | None,
    block: int,
) -> np.ndarray:
    """Process sig in blocks, applying change once at block >= change_at."""
    try:
        out = sig.astype(np.float32).copy()
        pending = change
        for pos in range(0, out.shape[0], block):
            cnt = min(block, out.shape[0] - pos)
            if pending is not None and pos >= change_at:
                pending(limiter)
                pending = None
            assert limiter.m_process_inplace(out[pos : pos + cnt], cnt) is True
        return out
    except Exception:
        raise
    finally:
        pass
