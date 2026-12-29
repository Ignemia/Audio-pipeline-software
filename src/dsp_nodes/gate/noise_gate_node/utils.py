"""Helper functions for NoiseGateNode telemetry emission."""

from src.dsp_core import DspBaseConstants, NodeTelemetry
from src.dsp_math import DspConstants, DspUnitConverter
from src.dsp_nodes.gate.enums import GateDetectMode
from src.dsp_nodes.gate.gate_block_reading import GateBlockReading
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.gate_settings import GateSettings
from src.dsp_nodes.gate.gate_telemetry_keys import GateTelemetryKeys


def Gate_Publish_Telemetry(
    telemetry: NodeTelemetry,
    reading: GateBlockReading,
    settings: GateSettings,
    detect_mode: GateDetectMode,
    sample_rate: int,
    is_calibrating: bool,
) -> bool:
    """Publish NoiseGateNode custom metrics onto NodeTelemetry."""
    try:
        gain_db = DspUnitConverter.s_LinearToDb(
            reading.m_gain_linear, floor_db=DspBaseConstants.SILENCE_DBFS
        )
        gain_reduction_db = max(DspConstants.ZERO, -gain_db)
        hold_rem_ms = DspUnitConverter.s_SamplesToMs(reading.m_hold_remaining_samples, sample_rate)

        telemetry.m_set_custom_metric(GateTelemetryKeys.GATE_STATE, reading.m_state.value)
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.INPUT_ENV_DBFS,
            round(reading.m_peak_dbfs, GateConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.GAIN_LINEAR, round(reading.m_gain_linear, GateConstants.GAIN_DECIMALS)
        )
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.GAIN_REDUCTION_DB,
            round(gain_reduction_db, GateConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(GateTelemetryKeys.OPEN_THRESH_DB, settings.m_thresh_db)
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.CLOSE_THRESH_DB, settings.m_get_effective_close_thresh_db()
        )
        telemetry.m_set_custom_metric(GateTelemetryKeys.DETECT_MODE, detect_mode.value)
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.HOLD_REMAINING_MS, round(hold_rem_ms, GateConstants.METRIC_DECIMALS)
        )
        telemetry.m_set_custom_metric(GateTelemetryKeys.IS_OPEN, reading.m_is_open)
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.AMBIENT_FLOOR_DBFS,
            round(reading.m_ambient_floor_dbfs, GateConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.EFFECTIVE_OPEN_THRESH_DB,
            round(reading.m_open_thresh_db, GateConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.EFFECTIVE_CLOSE_THRESH_DB,
            round(reading.m_close_thresh_db, GateConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(GateTelemetryKeys.IS_CALIBRATING, is_calibrating)
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.SIDECHAIN_ENABLED, settings.m_sidechain_enabled
        )
        return True
    except Exception:
        return False
    finally:
        pass
