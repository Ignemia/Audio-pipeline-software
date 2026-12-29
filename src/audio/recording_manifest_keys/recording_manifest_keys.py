"""Canonical JSON keys for RecordingManifest persistence and REST payloads."""


class RecordingManifestKeys:
    """Canonical JSON keys for RecordingManifest persistence and REST payloads."""

    RECORDING_ID: str = "recording_id"
    CREATED_ISO: str = "created_iso"
    SAMPLE_RATE: str = "sample_rate"
    FRAME_COUNT: str = "frame_count"
    DURATION_SEC: str = "duration_sec"
    AUDITION_MODE: str = "audition_mode"
    AUDITION_LABEL: str = "audition_label"
    SELECTED_NODE_IDS: str = "selected_node_ids"
    NODE_PARAMS_SNAPSHOT: str = "node_params_snapshot"
    RAW_PEAK_DBFS: str = "raw_peak_dbfs"
    RAW_RMS_DBFS: str = "raw_rms_dbfs"
    PROC_PEAK_DBFS: str = "proc_peak_dbfs"
    PROC_RMS_DBFS: str = "proc_rms_dbfs"
    PEAK_DELTA_DB: str = "peak_delta_db"
    RMS_DELTA_DB: str = "rms_delta_db"
    RAW_AUDIO_URL: str = "raw_audio_url"
    PROC_AUDIO_URL: str = "processed_audio_url"
    ENVIRONMENT_MODE: str = "environment_mode"
    AEC_AVG_ERLE_DB: str = "aec_avg_erle_db"
    LOOPBACK_DEVICE_NAME: str = "loopback_device_name"
    INPUT_DEVICE_NAME: str = "input_device_name"
    INPUT_DEVICE_INDEX: str = "input_device_index"
    NOTICE: str = "notice"  # what the user should know about a take that is not complete
