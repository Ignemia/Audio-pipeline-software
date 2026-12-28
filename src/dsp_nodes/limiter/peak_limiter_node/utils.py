"""Helper functions for PeakLimiterNode validation and telemetry emission."""

from src.dsp_core import DspBaseConstants, NodeTelemetry, ServiceResult, StatusCode
from src.dsp_math import DspPrimitiveConstants, DspValueValidator
from src.dsp_nodes.limiter.enums import LimiterReactionMode
from src.dsp_nodes.limiter.limiter_constants import LimiterConstants
from src.dsp_nodes.limiter.limiter_param_keys import LimiterParamKeys
from src.dsp_nodes.limiter.limiter_telemetry_keys import LimiterTelemetryKeys
from src.dsp_output_controls import SafetyLimiter


def Limiter_Validate_Param(param_name: str, value: object) -> ServiceResult[bool]:
    """Validate one limiter parameter without mutating limiter DSP state."""
    try:
        checked: ServiceResult[float] | ServiceResult[bool] | None = None
        if param_name == LimiterParamKeys.CEILING:
            checked = SafetyLimiter.s_ParseCeilingDb(value)
        elif param_name == LimiterParamKeys.RELEASE:
            checked = SafetyLimiter.s_ParseReleaseMs(value)
        elif param_name == LimiterParamKeys.LOOKAHEAD:
            checked = SafetyLimiter.s_ParseLookaheadMs(value)
        elif param_name == LimiterParamKeys.HOLD_MS:
            checked = SafetyLimiter.s_ParseHoldMs(value)
        elif param_name in (LimiterParamKeys.TRUE_PEAK, LimiterParamKeys.AUTO_RELEASE):
            checked = DspValueValidator.s_ParseBool(
                value, DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(name=param_name)
            )
        elif (
            param_name == LimiterParamKeys.REACTION_MODE
            and LimiterReactionMode.s_TryFromStr(value) is None
        ):
            return ServiceResult.s_Err(
                LimiterConstants.MSG_INVALID_REACTION_MODE,
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        if checked is not None and (checked.m_is_err() or checked.m_get_data() is None):
            return ServiceResult.s_Err(
                checked.m_get_message(),
                code=checked.m_get_code(),
                data=False,
            )
        return ServiceResult.s_Ok(True)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"Limiter parameter validation error: {exc}",
            code=StatusCode.INVALID_PARAMETER,
            data=False,
        )
    finally:
        pass


def Limiter_Publish_Telemetry(
    telemetry: NodeTelemetry,
    safety_limiter: SafetyLimiter,
    reaction_mode: LimiterReactionMode,
    headroom_db: float,
) -> bool:
    """Publish PeakLimiterNode telemetry custom metrics from current SafetyLimiter state."""
    try:
        decimals = DspBaseConstants.TELEMETRY_DECIMALS
        telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.GAIN_REDUCTION_DB,
            round(safety_limiter.m_get_last_gain_reduction_db(), decimals),
        )
        telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.IS_LIMITING,
            safety_limiter.m_is_limiting(),
        )
        telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.CEILING_DBFS,
            round(safety_limiter.m_get_ceiling_db(), decimals),
        )
        telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.INPUT_TRUE_PEAK_DBTP,
            round(safety_limiter.m_get_last_input_true_peak_dbtp(), decimals),
        )
        telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.OUTPUT_TRUE_PEAK_DBTP,
            round(safety_limiter.m_get_last_output_true_peak_dbtp(), decimals),
        )
        telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.HEADROOM_DB,
            round(headroom_db, decimals),
        )
        telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.LATENCY_SAMPLES,
            safety_limiter.m_get_latency_samples(),
        )
        telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.REACTION_MODE,
            reaction_mode.value,
        )
        telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.TRUE_PEAK,
            safety_limiter.m_get_true_peak(),
        )
        telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.AUTO_RELEASE,
            safety_limiter.m_get_auto_release(),
        )
        return True
    except Exception:
        return False
    finally:
        pass

