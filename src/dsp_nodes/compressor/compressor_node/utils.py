"""Telemetry publishing helpers for CompressorNode."""

from src.dsp_core import DspBaseConstants, NodeTelemetry
from src.dsp_math import DspConstants
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.compressor_telemetry_keys import CompressorTelemetryKeys
from src.dsp_nodes.compressor.effective_compressor_profile import EffectiveCompressorProfile
from src.dsp_nodes.compressor.enums import CompressorDetectMode


def Comp_Publish_Descriptor_Telemetry(
    telemetry: NodeTelemetry,
    profile: EffectiveCompressorProfile,
    detect_mode: CompressorDetectMode,
    latency_samples: int,
    auto_release: bool,
) -> bool:
    """Publish active compressor detector/threshold/ratio/latency descriptors."""
    try:
        decimals = DspBaseConstants.TELEMETRY_DECIMALS
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.DETECT_MODE, detect_mode.value)
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.EFFECTIVE_THRESH_DB, round(profile.m_thresh_db, decimals)
        )
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.EFFECTIVE_RATIO, round(profile.m_ratio, decimals)
        )
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.LATENCY_SAMPLES, latency_samples)
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.AUTO_RELEASE, auto_release)
        return True
    except Exception:
        return False
    finally:
        pass


def Comp_Publish_Idle_Telemetry(
    telemetry: NodeTelemetry,
    profile: EffectiveCompressorProfile,
    momentary_lufs: float,
    detect_mode: CompressorDetectMode,
    latency_samples: int,
    auto_release: bool,
) -> bool:
    """Publish idle compressor meter state after reset."""
    try:
        decimals = DspBaseConstants.TELEMETRY_DECIMALS
        silence = DspBaseConstants.SILENCE_DBFS
        rest_makeup = round(profile.m_makeup_db, decimals)
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.INPUT_DBFS, silence)
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.OUTPUT_DBFS, silence)
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.GAIN_REDUCTION_DB, DspConstants.ZERO
        )
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.WHISPER_BOOST_DB, DspConstants.ZERO
        )
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.MAKEUP_DB, rest_makeup)
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.TOTAL_GAIN_DB, rest_makeup)
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.MOMENTARY_LUFS, momentary_lufs)
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.IS_COMPRESSING, False)
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.IS_BOOSTING_WHISPERS, False)
        return Comp_Publish_Descriptor_Telemetry(
            telemetry, profile, detect_mode, latency_samples, auto_release
        )
    except Exception:
        return False
    finally:
        pass


def Comp_Publish_Block_Telemetry(
    telemetry: NodeTelemetry,
    profile: EffectiveCompressorProfile,
    in_dbfs: float,
    out_dbfs: float,
    max_gr_pos: float,
    max_up_pos: float,
    end_makeup_db: float,
    end_total_gain_db: float,
    momentary_lufs: float,
    detect_mode: CompressorDetectMode,
    latency_samples: int,
    auto_release: bool,
) -> bool:
    """Publish processed block meter telemetry onto NodeTelemetry."""
    try:
        decimals = DspBaseConstants.TELEMETRY_DECIMALS
        telemetry.m_set_custom_metric(CompressorTelemetryKeys.INPUT_DBFS, round(in_dbfs, decimals))
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.OUTPUT_DBFS, round(out_dbfs, decimals)
        )
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.GAIN_REDUCTION_DB, round(-max_gr_pos, decimals)
        )
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.WHISPER_BOOST_DB, round(max_up_pos, decimals)
        )
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.MAKEUP_DB, round(end_makeup_db, decimals)
        )
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.TOTAL_GAIN_DB, round(end_total_gain_db, decimals)
        )
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.MOMENTARY_LUFS, round(momentary_lufs, decimals)
        )
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.IS_COMPRESSING,
            max_gr_pos > CompressorConstants.ACTIVE_GR_THRESHOLD_DB,
        )
        telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.IS_BOOSTING_WHISPERS,
            max_up_pos > CompressorConstants.ACTIVE_UPWARD_THRESHOLD_DB,
        )
        return Comp_Publish_Descriptor_Telemetry(
            telemetry, profile, detect_mode, latency_samples, auto_release
        )
    except Exception:
        return False
    finally:
        pass

