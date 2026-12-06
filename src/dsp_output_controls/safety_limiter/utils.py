"""Parameter parsing and coefficient helpers scoped to SafetyLimiter."""

from src.dsp_core import ServiceResult
from src.dsp_math import DspUnitConverter, DspValueValidator
from src.dsp_output_controls.level_stage_constants import LevelStageConstants


def Limiter_Parse_Ceiling(value: object) -> ServiceResult[float]:
    """Validate finite ceiling_db within [-12.0, 0.0]."""
    try:
        return DspValueValidator.s_ParseFiniteFloat(
            value,
            LevelStageConstants.LIMITER_MIN_CEILING_DB,
            LevelStageConstants.LIMITER_MAX_CEILING_DB,
            LevelStageConstants.LIMITER_MSG_INVALID_CEILING,
        )
    except Exception as exc:
        return ServiceResult.s_Err(str(exc))
    finally:
        pass


def Limiter_Parse_Release(value: object) -> ServiceResult[float]:
    """Validate finite release_ms within [10.0, 500.0]."""
    try:
        return DspValueValidator.s_ParseFiniteFloat(
            value,
            LevelStageConstants.LIMITER_MIN_RELEASE_MS,
            LevelStageConstants.LIMITER_MAX_RELEASE_MS,
            LevelStageConstants.LIMITER_MSG_INVALID_RELEASE,
        )
    except Exception as exc:
        return ServiceResult.s_Err(str(exc))
    finally:
        pass


def Limiter_Parse_Lookahead(value: object) -> ServiceResult[float]:
    """Validate finite lookahead_ms within [0.5, 5.0]."""
    try:
        return DspValueValidator.s_ParseFiniteFloat(
            value,
            LevelStageConstants.LIMITER_MIN_LOOKAHEAD_MS,
            LevelStageConstants.LIMITER_MAX_LOOKAHEAD_MS,
            LevelStageConstants.LIMITER_MSG_INVALID_LOOKAHEAD,
        )
    except Exception as exc:
        return ServiceResult.s_Err(str(exc))
    finally:
        pass


def Limiter_Parse_Hold(value: object) -> ServiceResult[float]:
    """Validate finite hold_ms within [0.0, 5.0]."""
    try:
        return DspValueValidator.s_ParseFiniteFloat(
            value,
            LevelStageConstants.LIMITER_MIN_HOLD_MS,
            LevelStageConstants.LIMITER_MAX_HOLD_MS,
            LevelStageConstants.LIMITER_MSG_INVALID_HOLD,
        )
    except Exception as exc:
        return ServiceResult.s_Err(str(exc))
    finally:
        pass


def Limiter_Release_Coeffs(release_ms: float, sample_rate: int) -> tuple[float, float, float]:
    """Compute fast release, slow PDR decay, and slow PDR charge coefficients."""
    try:
        a_fast = DspUnitConverter.s_TimeMsToCoeff(release_ms, sample_rate)
        slow_ms = max(
            LevelStageConstants.LIMITER_PDR_SLOW_MIN_MS,
            min(
                LevelStageConstants.LIMITER_PDR_SLOW_MAX_MS,
                LevelStageConstants.LIMITER_PDR_SLOW_MULT * release_ms,
            ),
        )
        a_slow = DspUnitConverter.s_TimeMsToCoeff(slow_ms, sample_rate)
        charge_ms = max(
            LevelStageConstants.LIMITER_PDR_CHARGE_MIN_MS,
            LevelStageConstants.LIMITER_PDR_CHARGE_RATIO * release_ms,
        )
        a_charge = DspUnitConverter.s_TimeMsToCoeff(charge_ms, sample_rate)
        return (a_fast, a_slow, a_charge)
    except Exception:
        return (0.0, 0.0, 0.0)
    finally:
        pass
