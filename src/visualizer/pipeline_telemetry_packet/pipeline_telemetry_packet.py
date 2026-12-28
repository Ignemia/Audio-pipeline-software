"""Immutable snapshot of one pipeline telemetry frame for browser consumption."""

from typing import Any

from src.dsp_core import DspBaseConstants
from src.visualizer.pipeline_telemetry_keys import PipelineTelemetryKeys


class PipelineTelemetryPacket:
    """Immutable snapshot of one pipeline telemetry frame for browser consumption."""

    def __init__(
        self,
        timestamp_ns: int,
        total_dsp_us: float,
        deadline_us: float,
        headroom_pct: float,
        input_peak_dbfs: float,
        input_rms_dbfs: float,
        output_peak_dbfs: float,
        output_rms_dbfs: float,
        node_metrics: dict[str, dict[str, object]],
        overrun_count: int,
        underrun_count: int,
        audition_label: str,
        dropped_packets: int = 0,
        deadline_miss_count: int = 0,
        max_dsp_us: float = 0.0,
    ) -> None:
        """Initialize immutable pipeline telemetry snapshot."""
        try:
            self.__m_timestamp_ns: int = timestamp_ns
            self.__m_total_dsp_us: float = total_dsp_us
            self.__m_deadline_us: float = deadline_us
            self.__m_headroom_pct: float = headroom_pct
            self.__m_input_peak_dbfs: float = input_peak_dbfs
            self.__m_input_rms_dbfs: float = input_rms_dbfs
            self.__m_output_peak_dbfs: float = output_peak_dbfs
            self.__m_output_rms_dbfs: float = output_rms_dbfs
            self.__m_node_metrics: dict[str, dict[str, object]] = node_metrics
            self.__m_overrun_count: int = overrun_count
            self.__m_underrun_count: int = underrun_count
            self.__m_audition_label: str = audition_label
            self.__m_dropped_packets: int = dropped_packets
            self.__m_deadline_miss_count: int = deadline_miss_count
            self.__m_max_dsp_us: float = max_dsp_us
        except Exception as exc:
            raise RuntimeError(f"Failed initializing PipelineTelemetryPacket: {exc}") from exc
        finally:
            pass

    def m_get_timestamp_ns(self) -> int:
        """Return monotonic capture timestamp in nanoseconds."""
        try:
            return self.__m_timestamp_ns
        except Exception:
            return 0
        finally:
            pass

    def m_get_total_dsp_us(self) -> float:
        """Return total DSP processing time in microseconds."""
        try:
            return self.__m_total_dsp_us
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_deadline_us(self) -> float:
        """Return audio buffer real-time deadline in microseconds."""
        try:
            return self.__m_deadline_us
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_headroom_pct(self) -> float:
        """Return remaining buffer headroom percentage in [0.0, 100.0]."""
        try:
            return self.__m_headroom_pct
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_input_peak_dbfs(self) -> float:
        """Return smoothed input peak level in dBFS."""
        try:
            return self.__m_input_peak_dbfs
        except Exception:
            return DspBaseConstants.SILENCE_DBFS
        finally:
            pass

    def m_get_input_rms_dbfs(self) -> float:
        """Return smoothed input RMS level in dBFS."""
        try:
            return self.__m_input_rms_dbfs
        except Exception:
            return DspBaseConstants.SILENCE_DBFS
        finally:
            pass

    def m_get_output_peak_dbfs(self) -> float:
        """Return smoothed output peak level in dBFS."""
        try:
            return self.__m_output_peak_dbfs
        except Exception:
            return DspBaseConstants.SILENCE_DBFS
        finally:
            pass

    def m_get_output_rms_dbfs(self) -> float:
        """Return smoothed output RMS level in dBFS."""
        try:
            return self.__m_output_rms_dbfs
        except Exception:
            return DspBaseConstants.SILENCE_DBFS
        finally:
            pass

    def m_get_deadline_miss_count(self) -> int:
        """Return blocks whose DSP time exceeded their deadline since the last reset."""
        try:
            return self.__m_deadline_miss_count
        except Exception:
            return 0
        finally:
            pass

    def m_get_max_dsp_us(self) -> float:
        """Return the slowest block of the last one to two seconds in microseconds."""
        try:
            return self.__m_max_dsp_us
        except Exception:
            return 0.0
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Serialize packet to a JSON-safe dictionary."""
        try:
            return {
                PipelineTelemetryKeys.TIMESTAMP_NS: self.__m_timestamp_ns,
                PipelineTelemetryKeys.TOTAL_DSP_US: round(self.__m_total_dsp_us, 2),
                PipelineTelemetryKeys.DEADLINE_US: round(self.__m_deadline_us, 2),
                PipelineTelemetryKeys.HEADROOM_PCT: round(self.__m_headroom_pct, 2),
                PipelineTelemetryKeys.INPUT_PEAK_DBFS: round(self.__m_input_peak_dbfs, 2),
                PipelineTelemetryKeys.INPUT_RMS_DBFS: round(self.__m_input_rms_dbfs, 2),
                PipelineTelemetryKeys.OUTPUT_PEAK_DBFS: round(self.__m_output_peak_dbfs, 2),
                PipelineTelemetryKeys.OUTPUT_RMS_DBFS: round(self.__m_output_rms_dbfs, 2),
                PipelineTelemetryKeys.NODE_METRICS: dict(self.__m_node_metrics),
                PipelineTelemetryKeys.OVERRUN_COUNT: self.__m_overrun_count,
                PipelineTelemetryKeys.UNDERRUN_COUNT: self.__m_underrun_count,
                PipelineTelemetryKeys.AUDITION_LABEL: self.__m_audition_label,
                PipelineTelemetryKeys.DROPPED_PACKETS: self.__m_dropped_packets,
                PipelineTelemetryKeys.DEADLINE_MISS_COUNT: self.__m_deadline_miss_count,
                PipelineTelemetryKeys.MAX_DSP_US: round(self.__m_max_dsp_us, 2),
            }
        except Exception:
            return {}
        finally:
            pass

