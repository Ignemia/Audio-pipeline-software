"""Parameter dispatch and telemetry publishing helpers for EchoCancellationNode."""

import numpy as np

from src.dsp_core import DspBaseConstants, NodeConfigMode, NodeTelemetry, ServiceResult, StatusCode
from src.dsp_math import DspConstants, DspValueValidator, LevelMeter
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_param_keys import AecParamKeys
from src.dsp_nodes.aec.aec_parameter_config import AecParameterConfig
from src.dsp_nodes.aec.aec_telemetry_keys import AecTelemetryKeys
from src.dsp_nodes.aec.bulk_delay_estimator import BulkDelayEstimator
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector
from src.dsp_nodes.aec.enums import AecDelayMode, AecOperatingState
from src.dsp_nodes.aec.pbfdaf_echo_canceller import PbfdafEchoCanceller
from src.dsp_nodes.aec.spectral_post_filter_service import SpectralPostFilterService


def Aec_Parse_Param(param_name: str, value: object) -> ServiceResult[object]:
    """Side-effect-free parse of one AEC parameter into its canonical stored value.

    Unknown keys pass through unchanged, matching m_set_parameter.
    """
    try:
        float_specs = AecParameterConfig.s_FloatParamSpecs()
        if param_name in float_specs:
            spec = float_specs[param_name]
            parsed = DspValueValidator.s_ParseFiniteFloat(
                value, spec.m_minimum, spec.m_maximum, spec.m_message
            )
            num = parsed.m_get_data()
            if parsed.m_is_err() or num is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=value
                )
            return ServiceResult.s_Ok(num)
        if param_name in AecParameterConfig.s_BoolParamAttrs():
            parsed_b = DspValueValidator.s_ParseBool(value, AecConstants.MSG_INVALID_BOOL)
            flag = parsed_b.m_get_data()
            if parsed_b.m_is_err() or flag is None:
                return ServiceResult.s_Err(
                    parsed_b.m_get_message(), code=parsed_b.m_get_code(), data=value
                )
            return ServiceResult.s_Ok(flag)
        if param_name == AecParamKeys.REF_DEVICE:
            if not isinstance(value, str):
                return ServiceResult.s_Err(
                    AecConstants.MSG_INVALID_REF_DEVICE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=value,
                )
            return ServiceResult.s_Ok(value.strip() or AecConstants.DEFAULT_REF_DEVICE)
        if param_name == AecParamKeys.DELAY_MODE:
            mode = AecDelayMode.s_TryFromStr(value)
            if mode is None:
                return ServiceResult.s_Err(
                    AecConstants.MSG_INVALID_DELAY_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=value,
                )
            return ServiceResult.s_Ok(mode.value)
        return ServiceResult.s_Ok(value)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"Failed validating AEC parameter: {exc}", code=StatusCode.ERROR, data=value
        )
    finally:
        pass


def Aec_Apply_Validated_Param(
    cfg: AecParameterConfig,
    param_name: str,
    value: object,
    config_mode: NodeConfigMode,
    sample_rate: int,
    apply_basic_cb: object,
    pbfdaf: PbfdafEchoCanceller,
    dtd: DoubleTalkDetector,
    sync_post_cb: object,
) -> tuple[ServiceResult[bool], object]:
    """Validate and apply one AEC parameter; return (result, normalized_value_to_commit)."""
    try:
        parsed = Aec_Parse_Param(param_name, value)
        norm = parsed.m_get_data()
        if parsed.m_is_err():
            return (
                ServiceResult.s_Err(parsed.m_get_message(), code=parsed.m_get_code(), data=False),
                value,
            )
        float_specs = AecParameterConfig.s_FloatParamSpecs()
        bool_attrs = AecParameterConfig.s_BoolParamAttrs()
        done = True
        if param_name in float_specs and isinstance(norm, float):
            setattr(cfg, float_specs[param_name].m_field, norm)
            if (
                param_name == AecParamKeys.AEC_STRENGTH
                and config_mode == NodeConfigMode.BASIC
                and callable(apply_basic_cb)
            ):
                apply_basic_cb()
            elif param_name == AecParamKeys.TAIL_MS:
                done = pbfdaf.m_configure(sample_rate, norm)
            elif param_name == AecParamKeys.DTD_SENSITIVITY:
                done = dtd.m_set_sensitivity(norm)
            elif param_name in AecParameterConfig.s_PostFilterKeys() and callable(sync_post_cb):
                done = sync_post_cb() is True
        elif param_name in bool_attrs:
            setattr(cfg, bool_attrs[param_name], norm is True)
            if param_name == AecParamKeys.DEREVERB_ENABLED and callable(sync_post_cb):
                done = sync_post_cb() is True
        elif param_name == AecParamKeys.REF_DEVICE and isinstance(norm, str):
            cfg.m_ref_device = norm
        elif param_name == AecParamKeys.DELAY_MODE and isinstance(norm, str):
            cfg.m_delay_mode = AecDelayMode(norm)
        if not done:
            return (
                ServiceResult.s_Err(
                    AecConstants.MSG_SETUP_FAILED, code=StatusCode.ERROR, data=False
                ),
                value,
            )
        return (ServiceResult.s_Ok(True), norm)
    except Exception as exc:
        return (
            ServiceResult.s_Err(
                f"Failed validating AEC parameter: {exc}", code=StatusCode.ERROR, data=False
            ),
            value,
        )
    finally:
        pass


def Aec_Held_Db(
    pbfdaf: PbfdafEchoCanceller,
    post: SpectralPostFilterService,
    aec_on: bool,
    derev_on: bool,
) -> tuple[float, float]:
    """Return the (ERLE, dereverb reduction) dB to show while a block completes no new hop."""
    try:
        erle_db = pbfdaf.m_get_erle_db() if aec_on else DspConstants.ZERO
        derev_db = post.m_get_dereverb_reduction_db() if derev_on else DspConstants.ZERO
        return (erle_db, derev_db)
    except Exception:
        return (DspConstants.ZERO, DspConstants.ZERO)
    finally:
        pass


def Aec_Clear_Reference_History(
    delay_est: BulkDelayEstimator,
    dtd: DoubleTalkDetector,
    pbfdaf: PbfdafEchoCanceller,
    post: SpectralPostFilterService,
) -> bool:
    """Forget speaker sound from before a pause; keep the learned echo path and delay."""
    try:
        cleared = (
            delay_est.m_clear_history(),
            dtd.m_clear_history(),
            pbfdaf.m_clear_history(),
            post.m_clear_reference_history(),
        )
        return all(cleared)
    except Exception:
        return False
    finally:
        pass


def Aec_Configure_Post_Filter(post: SpectralPostFilterService, cfg: AecParameterConfig) -> bool:
    """Push the residual-echo and dereverb settings of cfg into the STFT post-filter."""
    try:
        return post.m_configure_post_params(
            res_depth_db=cfg.m_res_depth_db,
            gain_floor_db=cfg.m_gain_floor_db,
            dereverb_enabled=cfg.m_dereverb_enabled,
            dereverb_strength=cfg.m_dereverb_strength,
            room_rt60_ms=cfg.m_room_rt60_ms,
            early_reflect_ms=cfg.m_early_reflect_ms,
        )
    except Exception:
        return False
    finally:
        pass


def Aec_Publish_Idle_Telemetry(telemetry: NodeTelemetry) -> bool:
    """Publish idle-bypass AEC telemetry metrics."""
    try:
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.LOOPBACK_DBFS, DspBaseConstants.SILENCE_DBFS
        )
        telemetry.m_set_custom_metric(AecTelemetryKeys.LOOPBACK_ACTIVE, False)
        telemetry.m_set_custom_metric(AecTelemetryKeys.ESTIMATED_DELAY_MS, DspConstants.ZERO)
        telemetry.m_set_custom_metric(AecTelemetryKeys.DELAY_LOCKED, False)
        telemetry.m_set_custom_metric(AecTelemetryKeys.DIVERGENCE_RESETS, DspConstants.ZERO)
        telemetry.m_set_custom_metric(AecTelemetryKeys.ERLE_DB, DspConstants.ZERO)
        telemetry.m_set_custom_metric(AecTelemetryKeys.DTD_ACTIVE, False)
        telemetry.m_set_custom_metric(AecTelemetryKeys.DEREVERB_REDUCTION_DB, DspConstants.ZERO)
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.AEC_STATE, AecOperatingState.IDLE_NO_REF.value
        )
        telemetry.m_set_custom_metric(AecTelemetryKeys.HOWL_BINS_SUPPRESSED, 0)
        return True
    except Exception:
        return False
    finally:
        pass


def Aec_Publish_Active_Telemetry(
    telemetry: NodeTelemetry,
    ref_slice: np.ndarray,
    ref_active: bool,
    aec_effective: bool,
    erle_db: float,
    derev_db: float,
    delay_est: BulkDelayEstimator,
    dtd: DoubleTalkDetector,
    pbfdaf: PbfdafEchoCanceller,
    post: SpectralPostFilterService,
) -> bool:
    """Publish real-time AEC and Dereverb diagnostic custom metrics."""
    try:
        ref_dbfs = LevelMeter.s_RmsDbfs(ref_slice)
        locked = delay_est.m_is_locked()
        is_dtd = dtd.m_is_double_talk()
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.LOOPBACK_DBFS, round(ref_dbfs, AecConstants.METRIC_DECIMALS)
        )
        telemetry.m_set_custom_metric(AecTelemetryKeys.LOOPBACK_ACTIVE, ref_active)
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.ESTIMATED_DELAY_MS,
            round(delay_est.m_get_estimated_delay_ms(), AecConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(AecTelemetryKeys.DELAY_LOCKED, locked)
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.ERLE_DB, round(erle_db, AecConstants.METRIC_DECIMALS)
        )
        telemetry.m_set_custom_metric(AecTelemetryKeys.DTD_ACTIVE, is_dtd)
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.DEREVERB_REDUCTION_DB, round(derev_db, AecConstants.METRIC_DECIMALS)
        )
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.DIVERGENCE_RESETS,
            float(pbfdaf.m_get_divergence_resets()),
        )
        aec_state = AecOperatingState.c_FromRuntimeFlags(
            has_ref=(aec_effective and ref_active),
            locked=locked,
            dtd=is_dtd,
        )
        telemetry.m_set_custom_metric(AecTelemetryKeys.AEC_STATE, aec_state.value)
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.HOWL_BINS_SUPPRESSED,
            post.m_get_howl_bins_attenuated(),
        )
        return True
    except Exception:
        return False
    finally:
        pass
