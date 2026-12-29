"""Coefficient helpers scoped to SafetyLimiter."""

from src.dsp_math import DspUnitConverter
from src.dsp_output_controls.safety_limiter_constants import SafetyLimiterConstants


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
    except Exception as exc:
        raise ValueError(
            f"No release coefficients for {release_ms!r} ms at {sample_rate!r} Hz"
        ) from exc
    finally:
        pass
