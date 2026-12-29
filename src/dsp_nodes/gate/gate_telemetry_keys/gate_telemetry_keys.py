"""Canonical telemetry custom_metrics keys emitted by NoiseGateNode."""


class GateTelemetryKeys:
    """Canonical telemetry custom_metrics keys emitted by NoiseGateNode."""

    GATE_STATE: str = "gate_state"
    INPUT_ENV_DBFS: str = "input_env_dbfs"
    GAIN_LINEAR: str = "gain_linear"
    GAIN_REDUCTION_DB: str = "gain_reduction_db"
    OPEN_THRESH_DB: str = "open_thresh_db"
    CLOSE_THRESH_DB: str = "close_thresh_db"
    DETECT_MODE: str = "detect_mode"
    HOLD_REMAINING_MS: str = "hold_remaining_ms"
    IS_OPEN: str = "is_open"
    AMBIENT_FLOOR_DBFS: str = "ambient_floor_dbfs"
    EFFECTIVE_OPEN_THRESH_DB: str = "effective_open_thresh_db"
    EFFECTIVE_CLOSE_THRESH_DB: str = "effective_close_thresh_db"
    IS_CALIBRATING: str = "is_calibrating"
    CALIBRATION_RESULT: str = "calibration_result"  # only once a calibration was started
    SIDECHAIN_ENABLED: str = "sidechain_enabled"
    LATENCY_SAMPLES: str = "latency_samples"

