"""Canonical dictionary keys for pipeline telemetry JSON serialization."""


class PipelineTelemetryKeys:
    """Canonical dictionary keys for pipeline telemetry JSON serialization."""

    TIMESTAMP_NS: str = "timestamp_ns"
    TOTAL_DSP_US: str = "total_dsp_us"
    DEADLINE_US: str = "deadline_us"
    HEADROOM_PCT: str = "headroom_pct"
    INPUT_PEAK_DBFS: str = "input_peak_dbfs"
    INPUT_RMS_DBFS: str = "input_rms_dbfs"
    OUTPUT_PEAK_DBFS: str = "output_peak_dbfs"
    OUTPUT_RMS_DBFS: str = "output_rms_dbfs"
    NODE_METRICS: str = "node_metrics"
    OVERRUN_COUNT: str = "overrun_count"
    UNDERRUN_COUNT: str = "underrun_count"
    AUDITION_LABEL: str = "audition_label"
    DROPPED_PACKETS: str = "dropped_packets"
    DEADLINE_MISS_COUNT: str = "deadline_miss_count"
    MAX_DSP_US: str = "max_dsp_us"

