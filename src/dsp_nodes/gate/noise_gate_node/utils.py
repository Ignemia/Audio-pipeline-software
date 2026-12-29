"""Helper functions for NoiseGateNode telemetry emission."""

from src.dsp_core import DspBaseConstants, NodeTelemetry
from src.dsp_math import DspConstants, DspUnitConverter
from src.dsp_nodes.gate.enums import GateDetectMode, GateState
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.gate_telemetry_keys import GateTelemetryKeys


def Gate_Publish_Telemetry(
    telemetry: NodeTelemetry,
    end_state: GateState,
    peak_env_db: float,
    gain_linear: float,
    thresh_db: float,
    eff_close_thresh_db: float,
    detect_mode: GateDetectMode,
    hold_rem_samples: int,
    sample_rate: int,
    is_open: bool,
    amb_floor_db: float,
    open_eff: float,
    close_eff: float,
    is_calibrating: bool,
    sidechain_enabled: bool,
) -> bool:
    """Publish NoiseGateNode custom metrics onto NodeTelemetry."""
    try:
        gain_db = DspUnitConverter.s_LinearToDb(gain_linear, floor_db=DspBaseConstants.SILENCE_DBFS)
        gain_reduction_db = max(DspConstants.ZERO, -gain_db)
        hold_rem_ms = DspUnitConverter.s_SamplesToMs(hold_rem_samples, sample_rate)

        telemetry.m_set_custom_metric(GateTelemetryKeys.GATE_STATE, end_state.value)
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.INPUT_ENV_DBFS, round(peak_env_db, GateConstants.METRIC_DECIMALS)
        )
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.GAIN_LINEAR, round(gain_linear, GateConstants.GAIN_DECIMALS)
        )
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.GAIN_REDUCTION_DB,
            round(gain_reduction_db, GateConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(GateTelemetryKeys.OPEN_THRESH_DB, thresh_db)
        telemetry.m_set_custom_metric(GateTelemetryKeys.CLOSE_THRESH_DB, eff_close_thresh_db)
        telemetry.m_set_custom_metric(GateTelemetryKeys.DETECT_MODE, detect_mode.value)
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.HOLD_REMAINING_MS, round(hold_rem_ms, GateConstants.METRIC_DECIMALS)
        )
        telemetry.m_set_custom_metric(GateTelemetryKeys.IS_OPEN, is_open)
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.AMBIENT_FLOOR_DBFS, round(amb_floor_db, GateConstants.METRIC_DECIMALS)
        )
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.EFFECTIVE_OPEN_THRESH_DB,
            round(open_eff, GateConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.EFFECTIVE_CLOSE_THRESH_DB,
            round(close_eff, GateConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(GateTelemetryKeys.IS_CALIBRATING, is_calibrating)
        telemetry.m_set_custom_metric(GateTelemetryKeys.SIDECHAIN_ENABLED, sidechain_enabled)
        return True
    except Exception:
        return False
    finally:
        pass


def Gate_Publish_Idle_Telemetry(
    telemetry: NodeTelemetry,
    thresh_db: float,
    eff_close_thresh_db: float,
    detect_mode: GateDetectMode,
    gain_linear: float,
    sample_rate: int,
    sidechain_enabled: bool,
) -> bool:
    """Publish what a gate shows before its first block: closed, silent and not calibrating."""
    try:
        return Gate_Publish_Telemetry(
            telemetry=telemetry,
            end_state=GateState.CLOSED,
            peak_env_db=DspBaseConstants.SILENCE_DBFS,
            gain_linear=gain_linear,
            thresh_db=thresh_db,
            eff_close_thresh_db=eff_close_thresh_db,
            detect_mode=detect_mode,
            hold_rem_samples=0,
            sample_rate=sample_rate,
            is_open=False,
            amb_floor_db=GateConstants.FLOOR_INIT_DBFS,
            open_eff=thresh_db,
            close_eff=eff_close_thresh_db,
            is_calibrating=False,
            sidechain_enabled=sidechain_enabled,
        )
    except Exception:
        return False
    finally:
        pass
