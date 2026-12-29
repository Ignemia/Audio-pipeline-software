"""Immutable snapshot of one pipeline telemetry frame for browser consumption."""

from dataclasses import dataclass
from typing import Any

from src.visualizer.pipeline_telemetry_keys import PipelineTelemetryKeys
from src.visualizer.telemetry_constants import TelemetryConstants


@dataclass(frozen=True, eq=False)
class PipelineTelemetryPacket:
    """Immutable snapshot of one pipeline telemetry frame for browser consumption."""

    m_timestamp_ns: int
    m_total_dsp_us: float
    m_deadline_us: float
    m_headroom_pct: float
    m_input_peak_dbfs: float
    m_input_rms_dbfs: float
    m_output_peak_dbfs: float
    m_output_rms_dbfs: float
    m_node_metrics: dict[str, dict[str, object]]
    m_overrun_count: int
    m_underrun_count: int
    m_audition_label: str
    m_deadline_miss_count: int = 0
    m_max_dsp_us: float = 0.0

    def m_to_dict(self) -> dict[str, Any]:
        """Serialize packet to a JSON-safe dictionary."""
        try:
            digits = TelemetryConstants.ROUND_DIGITS
            return {
                PipelineTelemetryKeys.TIMESTAMP_NS: self.m_timestamp_ns,
                PipelineTelemetryKeys.TOTAL_DSP_US: round(self.m_total_dsp_us, digits),
                PipelineTelemetryKeys.DEADLINE_US: round(self.m_deadline_us, digits),
                PipelineTelemetryKeys.HEADROOM_PCT: round(self.m_headroom_pct, digits),
                PipelineTelemetryKeys.INPUT_PEAK_DBFS: round(self.m_input_peak_dbfs, digits),
                PipelineTelemetryKeys.INPUT_RMS_DBFS: round(self.m_input_rms_dbfs, digits),
                PipelineTelemetryKeys.OUTPUT_PEAK_DBFS: round(self.m_output_peak_dbfs, digits),
                PipelineTelemetryKeys.OUTPUT_RMS_DBFS: round(self.m_output_rms_dbfs, digits),
                PipelineTelemetryKeys.NODE_METRICS: dict(self.m_node_metrics),
                PipelineTelemetryKeys.OVERRUN_COUNT: self.m_overrun_count,
                PipelineTelemetryKeys.UNDERRUN_COUNT: self.m_underrun_count,
                PipelineTelemetryKeys.AUDITION_LABEL: self.m_audition_label,
                PipelineTelemetryKeys.DEADLINE_MISS_COUNT: self.m_deadline_miss_count,
                PipelineTelemetryKeys.MAX_DSP_US: round(self.m_max_dsp_us, digits),
            }
        except Exception:
            return {}
        finally:
            pass
