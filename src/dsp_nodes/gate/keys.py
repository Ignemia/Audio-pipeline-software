"""GATE Parameter and telemetry keys.."""




class GateParamKeys:
    """Canonical parameter keys matching mockup JSON state."""

    THRESH: str = "thresh"
    CLOSE_THRESH: str = "closeThresh"
    ATTACK: str = "attack"
    HOLD: str = "hold"
    RELEASE: str = "release"
    FLOOR: str = "floor"
    DETECT_MODE: str = "detectMode"
    SIDECHAIN_ENABLED: str = "sidechainEnabled"
    SIDECHAIN_HPF_HZ: str = "sidechainHpfHz"
    SIDECHAIN_LPF_HZ: str = "sidechainLpfHz"
    RMS_WINDOW_MS: str = "rmsWindowMs"
    AUTO_FLOOR_MARGIN: str = "autoFloorMargin"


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
    SIDECHAIN_ENABLED: str = "sidechain_enabled"
