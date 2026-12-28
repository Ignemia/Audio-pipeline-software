"""Writes the compressor meters and settings into the node telemetry."""

from src.dsp_core import DspBaseConstants, NodeTelemetry
from src.dsp_math import DspConstants
from src.dsp_nodes.compressor.compressor_block_reading import CompressorBlockReading
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.compressor_parameter_config import CompressorParameterConfig
from src.dsp_nodes.compressor.compressor_telemetry_keys import CompressorTelemetryKeys
from src.dsp_nodes.compressor.effective_compressor_profile import EffectiveCompressorProfile


class CompressorTelemetryPublisher:
    """Publishes block and idle meters of one CompressorNode."""

    def __init__(self, telemetry: NodeTelemetry, config: CompressorParameterConfig) -> None:
        """Keep the node's telemetry and the settings that are shown with every reading."""
        try:
            self.__m_telemetry: NodeTelemetry = telemetry
            self.__m_config: CompressorParameterConfig = config
        except Exception as exc:
            raise RuntimeError(f"Failed initializing CompressorTelemetryPublisher: {exc}") from exc
        finally:
            pass

    def m_publish_idle(
        self,
        profile: EffectiveCompressorProfile,
        latency_samples: int,
        momentary_lufs: float,
    ) -> bool:
        """Publish idle compressor meter state after reset."""
        try:
            silence = DspBaseConstants.SILENCE_DBFS
            rest_makeup = round(profile.m_makeup_db, DspBaseConstants.TELEMETRY_DECIMALS)
            metric = self.__m_telemetry.m_set_custom_metric
            metric(CompressorTelemetryKeys.INPUT_DBFS, silence)
            metric(CompressorTelemetryKeys.OUTPUT_DBFS, silence)
            metric(CompressorTelemetryKeys.GAIN_REDUCTION_DB, DspConstants.ZERO)
            metric(CompressorTelemetryKeys.WHISPER_BOOST_DB, DspConstants.ZERO)
            metric(CompressorTelemetryKeys.MAKEUP_DB, rest_makeup)
            metric(CompressorTelemetryKeys.TOTAL_GAIN_DB, rest_makeup)
            metric(CompressorTelemetryKeys.MOMENTARY_LUFS, momentary_lufs)
            metric(CompressorTelemetryKeys.IS_COMPRESSING, False)
            metric(CompressorTelemetryKeys.IS_BOOSTING_WHISPERS, False)
            return self.__m_publish_descriptors(profile, latency_samples)
        except Exception:
            return False
        finally:
            pass

    def m_publish_block(
        self,
        profile: EffectiveCompressorProfile,
        latency_samples: int,
        reading: CompressorBlockReading,
    ) -> bool:
        """Publish the meters of a processed block."""
        try:
            decimals = DspBaseConstants.TELEMETRY_DECIMALS
            metric = self.__m_telemetry.m_set_custom_metric
            metric(CompressorTelemetryKeys.INPUT_DBFS, round(reading.m_input_dbfs, decimals))
            metric(CompressorTelemetryKeys.OUTPUT_DBFS, round(reading.m_output_dbfs, decimals))
            metric(
                CompressorTelemetryKeys.GAIN_REDUCTION_DB,
                round(-reading.m_max_gain_reduction_db, decimals),
            )
            metric(
                CompressorTelemetryKeys.WHISPER_BOOST_DB, round(reading.m_max_upward_db, decimals)
            )
            metric(CompressorTelemetryKeys.MAKEUP_DB, round(reading.m_makeup_db, decimals))
            metric(CompressorTelemetryKeys.TOTAL_GAIN_DB, round(reading.m_total_gain_db, decimals))
            metric(
                CompressorTelemetryKeys.MOMENTARY_LUFS, round(reading.m_momentary_lufs, decimals)
            )
            metric(
                CompressorTelemetryKeys.IS_COMPRESSING,
                reading.m_max_gain_reduction_db > CompressorConstants.ACTIVE_GR_THRESHOLD_DB,
            )
            metric(
                CompressorTelemetryKeys.IS_BOOSTING_WHISPERS,
                reading.m_max_upward_db > CompressorConstants.ACTIVE_UPWARD_THRESHOLD_DB,
            )
            return self.__m_publish_descriptors(profile, latency_samples)
        except Exception:
            return False
        finally:
            pass

    def __m_publish_descriptors(
        self, profile: EffectiveCompressorProfile, latency_samples: int
    ) -> bool:
        """Publish active detector, threshold, ratio, latency and release descriptors."""
        try:
            decimals = DspBaseConstants.TELEMETRY_DECIMALS
            metric = self.__m_telemetry.m_set_custom_metric
            metric(CompressorTelemetryKeys.DETECT_MODE, self.__m_config.m_detect_mode.value)
            metric(
                CompressorTelemetryKeys.EFFECTIVE_THRESH_DB, round(profile.m_thresh_db, decimals)
            )
            metric(CompressorTelemetryKeys.EFFECTIVE_RATIO, round(profile.m_ratio, decimals))
            metric(CompressorTelemetryKeys.LATENCY_SAMPLES, latency_samples)
            metric(CompressorTelemetryKeys.AUTO_RELEASE, self.__m_config.m_auto_release)
            return True
        except Exception:
            return False
        finally:
            pass
