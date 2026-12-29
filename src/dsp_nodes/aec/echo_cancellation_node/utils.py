"""Engine set-up and telemetry publishing helpers for EchoCancellationNode."""

import numpy as np

from src.dsp_core import DspBaseConstants, NodeTelemetry
from src.dsp_math import DspConstants, LevelMeter
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_settings import AecSettings
from src.dsp_nodes.aec.aec_telemetry_keys import AecTelemetryKeys
from src.dsp_nodes.aec.bulk_delay_estimator import BulkDelayEstimator
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector
from src.dsp_nodes.aec.enums import AecOperatingState
from src.dsp_nodes.aec.pbfdaf_echo_canceller import PbfdafEchoCanceller
from src.dsp_nodes.aec.spectral_post_filter_service import SpectralPostFilterService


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


def Aec_Configure_Post_Filter(post: SpectralPostFilterService, settings: AecSettings) -> bool:
    """Push the residual-echo and dereverb settings into the STFT post-filter."""
    try:
        return post.m_configure_post_params(
            res_depth_db=settings.m_res_depth_db,
            gain_floor_db=settings.m_gain_floor_db,
            dereverb_enabled=settings.m_dereverb_enabled,
            dereverb_strength=settings.m_dereverb_strength,
            room_rt60_ms=settings.m_room_rt60_ms,
            early_reflect_ms=settings.m_early_reflect_ms,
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
    delay_est: BulkDelayEstimator,
    dtd: DoubleTalkDetector,
    pbfdaf: PbfdafEchoCanceller,
    post: SpectralPostFilterService,
) -> bool:
    """Publish real-time AEC and Dereverb diagnostic custom metrics."""
    try:
        ref_dbfs = LevelMeter.s_BlockRmsDbfs(ref_slice)
        locked = delay_est.m_is_locked()
        is_dtd = dtd.m_is_double_talk()
        erle_db = pbfdaf.m_get_erle_db() if aec_effective else DspConstants.ZERO
        derev_db = post.m_get_dereverb_reduction_db()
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
