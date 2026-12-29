"""Keys of the speaker loopback payloads."""


class LoopbackJsonKeys:
    """Keys of the loopback device, status and diagnostic payloads."""

    ID: str = "endpoint_id"
    NAME: str = "name"
    SAMPLE_RATE: str = "sample_rate"
    CHANNELS: str = "channels"
    IS_DEFAULT: str = "is_default"
    ENABLED: str = "enabled"
    STATE: str = "state"
    REASON: str = "reason"  # why the capture is lost, else empty
    REFERENCE: str = "reference"
    HAS_SIGNAL: str = "has_signal"
    LEVEL_DBFS: str = "level_dbfs"
    DRIFT_PPM: str = "drift_ppm"
    FILL_MS: str = "fill_ms"
    TARGET_FILL_MS: str = "target_fill_ms"
    UNDERRUN_COUNT: str = "underrun_count"
    HARD_SKIP_COUNT: str = "hard_skip_count"
    DISCONTINUITY_COUNT: str = "discontinuity_count"
    EVENT_DRIVEN: str = "event_driven"
    SILENT_KEEPER_ACTIVE: str = "silent_keeper_active"
    PRIMED: str = "primed"
    READ_ERROR_COUNT: str = "read_error_count"
    PACKET_ERROR_COUNT: str = "packet_error_count"
