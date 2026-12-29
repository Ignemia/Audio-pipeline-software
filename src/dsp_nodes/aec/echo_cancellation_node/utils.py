"""Telemetry publishing helpers for EchoCancellationNode."""

import numpy as np

from src.dsp_core import DspBaseConstants, NodeTelemetry
from src.dsp_math import DspConstants, LevelMeter
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_telemetry_keys import AecTelemetryKeys
from src.dsp_nodes.aec.echo_hop_reading import EchoHopReading
from src.dsp_nodes.aec.enums import AecOperatingState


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
    reading: EchoHopReading,
    ref_slice: np.ndarray,
    ref_active: bool,
    aec_effective: bool,
) -> bool:
    """Publish real-time AEC and Dereverb diagnostic custom metrics."""
    try:
        ref_dbfs = LevelMeter.s_BlockRmsDbfs(ref_slice)
        erle_db = reading.m_erle_db if aec_effective else DspConstants.ZERO
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.LOOPBACK_DBFS, round(ref_dbfs, AecConstants.METRIC_DECIMALS)
        )
        telemetry.m_set_custom_metric(AecTelemetryKeys.LOOPBACK_ACTIVE, ref_active)
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.ESTIMATED_DELAY_MS,
            round(reading.m_delay_ms, AecConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(AecTelemetryKeys.DELAY_LOCKED, reading.m_is_delay_locked)
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.ERLE_DB, round(erle_db, AecConstants.METRIC_DECIMALS)
        )
        telemetry.m_set_custom_metric(AecTelemetryKeys.DTD_ACTIVE, reading.m_is_double_talk)
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.DEREVERB_REDUCTION_DB,
            round(reading.m_dereverb_reduction_db, AecConstants.METRIC_DECIMALS),
        )
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.DIVERGENCE_RESETS,
            float(reading.m_divergence_resets),
        )
        aec_state = AecOperatingState.c_FromRuntimeFlags(
            has_ref=(aec_effective and ref_active),
            locked=reading.m_is_delay_locked,
            dtd=reading.m_is_double_talk,
        )
        telemetry.m_set_custom_metric(AecTelemetryKeys.AEC_STATE, aec_state.value)
        telemetry.m_set_custom_metric(
            AecTelemetryKeys.HOWL_BINS_SUPPRESSED,
            reading.m_howl_bins,
        )
        return True
    except Exception:
        return False
    finally:
        pass
