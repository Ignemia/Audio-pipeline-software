"""Telemetry emission helper for HighPassFilterNode."""

from src.dsp_core import NodeTelemetry
from src.dsp_math import HighPassSlopeCrossfader
from src.dsp_nodes.highpass.hpf_constants import HpfConstants
from src.dsp_nodes.highpass.hpf_parameter_config import HpfParameterConfig
from src.dsp_nodes.highpass.hpf_telemetry_keys import HpfTelemetryKeys


def Hpf_Publish_Telemetry(
    telemetry: NodeTelemetry,
    config: HpfParameterConfig,
    slope_fader: HighPassSlopeCrossfader,
    effective_q: float,
    response_db: tuple[float, float],
) -> bool:
    """Publish HighPassFilterNode custom metrics; response_db = (gain at fc, gain at fc/2)."""
    try:
        dec = HpfConstants.METRIC_DECIMALS
        slope = config.m_get_slope()
        engine = slope_fader.m_get_active_engine()
        metrics: dict[str, float | str | bool] = {
            HpfTelemetryKeys.CUTOFF_HZ: config.m_get_cutoff_hz(),
            HpfTelemetryKeys.SMOOTHED_CUTOFF_HZ: round(engine.m_get_smoothed_cutoff_hz(), dec),
            HpfTelemetryKeys.SLOPE: slope.value,
            HpfTelemetryKeys.ORDER: slope.m_get_order_int(),
            HpfTelemetryKeys.Q_FACTOR: config.m_get_q_factor(),
            HpfTelemetryKeys.EFFECTIVE_Q_FACTOR: round(effective_q, HpfConstants.Q_DECIMALS),
            HpfTelemetryKeys.GAIN_AT_CUTOFF_DB: round(response_db[0], dec),
            HpfTelemetryKeys.ATTENUATION_HALF_FC_DB: round(response_db[1], dec),
            HpfTelemetryKeys.IS_SLOPE_TRANSITIONING: slope_fader.m_is_transitioning(),
        }
        for key, value in metrics.items():
            telemetry.m_set_custom_metric(key, value)
        return True
    except Exception:
        return False
    finally:
        pass
