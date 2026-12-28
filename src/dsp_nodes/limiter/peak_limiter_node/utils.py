"""Helper function for PeakLimiterNode telemetry emission."""

from src.dsp_core import DspBaseConstants, NodeTelemetry
from src.dsp_nodes.limiter.enums import LimiterReactionMode
from src.dsp_nodes.limiter.limiter_telemetry_keys import LimiterTelemetryKeys
from src.dsp_output_controls import SafetyLimiter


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

