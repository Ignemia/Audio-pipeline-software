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
        minimum, maximum, message = spec
        return DspValueValidator.s_ParseFiniteFloat(value, minimum, maximum, message)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"Parameter parse error: {exc}",
            code=StatusCode.INVALID_PARAMETER,
            data=0.0,
        )
    finally:
        pass


def Gate_Parse_Param(param_name: str, value: object) -> ServiceResult[object]:
    """Side-effect-free parse of one gate parameter into its canonical stored value.

    Unknown keys pass through unchanged, matching m_set_parameter.
    """
    try:
        if param_name == GateParamKeys.DETECT_MODE:
            parsed_mode = GateDetectMode.s_TryFromStr(value)
            if parsed_mode is None:
                return ServiceResult.s_Err(
                    GateConstants.MSG_INVALID_DETECT_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=value,
                )
            return ServiceResult.s_Ok(parsed_mode.value)
        if param_name in (GateParamKeys.SIDECHAIN_ENABLED, GateParamKeys.AUTO_FLOOR_MARGIN):
            parsed_b = DspValueValidator.s_ParseBool(value, GateConstants.MSG_INVALID_BOOL)
            flag = parsed_b.m_get_data()
            if parsed_b.m_is_err() or flag is None:
                return ServiceResult.s_Err(
                    parsed_b.m_get_message(), code=parsed_b.m_get_code(), data=value
                )
            return ServiceResult.s_Ok(flag)
        if param_name in (
            GateParamKeys.THRESH,
            GateParamKeys.CLOSE_THRESH,
            GateParamKeys.ATTACK,
            GateParamKeys.HOLD,
            GateParamKeys.RELEASE,
            GateParamKeys.FLOOR,
            GateParamKeys.SIDECHAIN_HPF_HZ,
            GateParamKeys.SIDECHAIN_LPF_HZ,
            GateParamKeys.RMS_WINDOW_MS,
            GateParamKeys.LOOKAHEAD_MS,
        ):
            parsed = Gate_Parse_Float_Param(param_name, value)
            numeric = parsed.m_get_data()
            if parsed.m_is_err() or numeric is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=value
                )
            return ServiceResult.s_Ok(numeric)
        return ServiceResult.s_Ok(value)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"Parameter parse error: {exc}", code=StatusCode.INVALID_PARAMETER, data=value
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
