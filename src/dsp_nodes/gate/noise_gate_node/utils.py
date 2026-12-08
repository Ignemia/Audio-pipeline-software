"""Helper functions for NoiseGateNode parameter parsing and telemetry emission."""

from src.dsp_core import DspBaseConstants, NodeTelemetry, ServiceResult, StatusCode
from src.dsp_math import DspConstants, DspUnitConverter, DspValueValidator
from src.dsp_nodes.gate.enums import GateDetectMode, GateState
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.gate_param_keys import GateParamKeys
from src.dsp_nodes.gate.gate_telemetry_keys import GateTelemetryKeys


def Gate_Batch_Preserves_Close_Thresh(params: dict[str, object]) -> bool:
    """Return True when batch includes valid closeThresh <= thresh pair."""
    preserves = False
    try:
        if GateParamKeys.THRESH not in params or GateParamKeys.CLOSE_THRESH not in params:
            return False
        parsed_t = DspValueValidator.s_ParseFiniteFloat(
            params[GateParamKeys.THRESH],
            GateConstants.MIN_THRESH_DB,
            GateConstants.MAX_THRESH_DB,
            GateConstants.MSG_INVALID_THRESH,
        )
        parsed_c = DspValueValidator.s_ParseFiniteFloat(
            params[GateParamKeys.CLOSE_THRESH],
            GateConstants.MIN_THRESH_DB,
            GateConstants.MAX_THRESH_DB,
            GateConstants.MSG_INVALID_CLOSE_THRESH,
        )
        t_val = parsed_t.m_get_data()
        c_val = parsed_c.m_get_data()
        if (
            parsed_t.m_is_ok()
            and parsed_c.m_is_ok()
            and t_val is not None
            and c_val is not None
            and c_val <= t_val
        ):
            preserves = True
        return preserves
    except Exception:
        return False
    finally:
        pass


def Gate_Parse_Float_Param(param_name: str, value: object) -> ServiceResult[float]:
    """Validate finite numeric NoiseGateNode parameter using canonical bounds table."""
    try:
        bounds: dict[str, tuple[float, float, str]] = {
            GateParamKeys.THRESH: (
                GateConstants.MIN_THRESH_DB,
                GateConstants.MAX_THRESH_DB,
                GateConstants.MSG_INVALID_THRESH,
            ),
            GateParamKeys.CLOSE_THRESH: (
                GateConstants.MIN_THRESH_DB,
                GateConstants.MAX_THRESH_DB,
                GateConstants.MSG_INVALID_CLOSE_THRESH,
            ),
            GateParamKeys.ATTACK: (
                GateConstants.MIN_ATTACK_MS,
                GateConstants.MAX_ATTACK_MS,
                GateConstants.MSG_INVALID_ATTACK,
            ),
            GateParamKeys.HOLD: (
                GateConstants.MIN_HOLD_MS,
                GateConstants.MAX_HOLD_MS,
                GateConstants.MSG_INVALID_HOLD,
            ),
            GateParamKeys.RELEASE: (
                GateConstants.MIN_RELEASE_MS,
                GateConstants.MAX_RELEASE_MS,
                GateConstants.MSG_INVALID_RELEASE,
            ),
            GateParamKeys.FLOOR: (
                GateConstants.MIN_FLOOR_DB,
                GateConstants.MAX_FLOOR_DB,
                GateConstants.MSG_INVALID_FLOOR,
            ),
            GateParamKeys.SIDECHAIN_HPF_HZ: (
                GateConstants.MIN_SIDECHAIN_HPF_HZ,
                GateConstants.MAX_SIDECHAIN_HPF_HZ,
                GateConstants.MSG_INVALID_SC_HPF,
            ),
            GateParamKeys.SIDECHAIN_LPF_HZ: (
                GateConstants.MIN_SIDECHAIN_LPF_HZ,
                GateConstants.MAX_SIDECHAIN_LPF_HZ,
                GateConstants.MSG_INVALID_SC_LPF,
            ),
            GateParamKeys.RMS_WINDOW_MS: (
                GateConstants.MIN_RMS_WINDOW_MS,
                GateConstants.MAX_RMS_WINDOW_MS,
                GateConstants.MSG_INVALID_RMS_WINDOW,
            ),
            GateParamKeys.LOOKAHEAD_MS: (
                GateConstants.MIN_LOOKAHEAD_MS,
                GateConstants.MAX_LOOKAHEAD_MS,
                GateConstants.MSG_INVALID_LOOKAHEAD,
            ),
        }
        spec = bounds.get(param_name)
        if spec is None:
            return ServiceResult.s_Err(
                f"Unknown float gate parameter: {param_name}",
                code=StatusCode.INVALID_PARAMETER,
                data=0.0,
            )
        return DspValueValidator.s_ParseFiniteFloat(value, spec[0], spec[1], spec[2])
    except Exception as exc:
        return ServiceResult.s_Err(
            f"Parameter parse error: {exc}",
            code=StatusCode.INVALID_PARAMETER,
            data=0.0,
        )
    finally:
        pass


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
        hold_rem_ms = float(hold_rem_samples) * DspConstants.MS_PER_SEC / float(sample_rate)

        telemetry.m_set_custom_metric(GateTelemetryKeys.GATE_STATE, end_state.value)
        telemetry.m_set_custom_metric(GateTelemetryKeys.INPUT_ENV_DBFS, round(peak_env_db, 2))
        telemetry.m_set_custom_metric(GateTelemetryKeys.GAIN_LINEAR, round(gain_linear, 6))
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.GAIN_REDUCTION_DB, round(gain_reduction_db, 2)
        )
        telemetry.m_set_custom_metric(GateTelemetryKeys.OPEN_THRESH_DB, thresh_db)
        telemetry.m_set_custom_metric(GateTelemetryKeys.CLOSE_THRESH_DB, eff_close_thresh_db)
        telemetry.m_set_custom_metric(GateTelemetryKeys.DETECT_MODE, detect_mode.value)
        telemetry.m_set_custom_metric(GateTelemetryKeys.HOLD_REMAINING_MS, round(hold_rem_ms, 2))
        telemetry.m_set_custom_metric(GateTelemetryKeys.IS_OPEN, is_open)
        telemetry.m_set_custom_metric(GateTelemetryKeys.AMBIENT_FLOOR_DBFS, round(amb_floor_db, 2))
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.EFFECTIVE_OPEN_THRESH_DB, round(open_eff, 2)
        )
        telemetry.m_set_custom_metric(
            GateTelemetryKeys.EFFECTIVE_CLOSE_THRESH_DB, round(close_eff, 2)
        )
        telemetry.m_set_custom_metric(GateTelemetryKeys.IS_CALIBRATING, is_calibrating)
        telemetry.m_set_custom_metric(GateTelemetryKeys.SIDECHAIN_ENABLED, sidechain_enabled)
        return True
    except Exception:
        return False
    finally:
        pass
