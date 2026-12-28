"""Parameter parsing and coefficient helpers scoped to SafetyLimiter."""

from src.dsp_core import ServiceResult
from src.dsp_math import DspUnitConverter, DspValueValidator
from src.dsp_output_controls.safety_limiter_constants import SafetyLimiterConstants


def Limiter_Parse_Ceiling(value: object) -> ServiceResult[float]:
    """Validate finite ceiling_db within the allowed range."""
    try:
        return DspValueValidator.s_ParseFiniteFloat(
            value,
            SafetyLimiterConstants.MIN_CEILING_DB,
            SafetyLimiterConstants.MAX_CEILING_DB,
            SafetyLimiterConstants.MSG_INVALID_CEILING,
        )
    except Exception as exc:
        return ServiceResult.s_Err(str(exc))
    finally:
        pass


def Limiter_Parse_Release(value: object) -> ServiceResult[float]:
    """Validate finite release_ms within the allowed range."""
    try:
        return DspValueValidator.s_ParseFiniteFloat(
            value,
            SafetyLimiterConstants.MIN_RELEASE_MS,
            SafetyLimiterConstants.MAX_RELEASE_MS,
            SafetyLimiterConstants.MSG_INVALID_RELEASE,
        )
    except Exception as exc:
        return ServiceResult.s_Err(str(exc))
    finally:
        pass


def Limiter_Parse_Lookahead(value: object) -> ServiceResult[float]:
    """Validate finite lookahead_ms within the allowed range."""
    try:
        return DspValueValidator.s_ParseFiniteFloat(
            value,
            SafetyLimiterConstants.MIN_LOOKAHEAD_MS,
            SafetyLimiterConstants.MAX_LOOKAHEAD_MS,
            SafetyLimiterConstants.MSG_INVALID_LOOKAHEAD,
        )
    except Exception as exc:
        return ServiceResult.s_Err(str(exc))
    finally:
        pass


def Limiter_Parse_Hold(value: object) -> ServiceResult[float]:
    """Validate finite hold_ms within the allowed range."""
    try:
        return DspValueValidator.s_ParseFiniteFloat(
            value,
            SafetyLimiterConstants.MIN_HOLD_MS,
            SafetyLimiterConstants.MAX_HOLD_MS,
            SafetyLimiterConstants.MSG_INVALID_HOLD,
        )
    except Exception as exc:
        return ServiceResult.s_Err(str(exc))
    finally:
        pass


def Limiter_Release_Coeffs(release_ms: float, sample_rate: int) -> tuple[float, float, float]:
    """Compute fast release, slow PDR decay, and slow PDR charge coefficients."""
    try:
        fast_coeff = DspUnitConverter.s_TimeMsToCoeff(release_ms, sample_rate)
        slow_ms = max(
            SafetyLimiterConstants.PDR_SLOW_MIN_MS,
            min(
                SafetyLimiterConstants.PDR_SLOW_MAX_MS,
                SafetyLimiterConstants.PDR_SLOW_MULT * release_ms,
            ),
        )
        slow_decay_coeff = DspUnitConverter.s_TimeMsToCoeff(slow_ms, sample_rate)
        charge_ms = max(
            SafetyLimiterConstants.PDR_CHARGE_MIN_MS,
            SafetyLimiterConstants.PDR_CHARGE_RATIO * release_ms,
        )
        slow_charge_coeff = DspUnitConverter.s_TimeMsToCoeff(charge_ms, sample_rate)
        return (fast_coeff, slow_decay_coeff, slow_charge_coeff)
    except Exception:
        return (0.0, 0.0, 0.0)
    finally:
        pass
