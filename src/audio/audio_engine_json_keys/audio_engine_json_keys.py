"""Keys of the engine configuration payload."""


class AudioEngineJsonKeys:
    """Keys of the engine configuration in GET /api/state."""

    INPUT_DEVICE_INDEX: str = "input_device_index"
    SAMPLE_RATE: str = "sample_rate"
    INPUT_SAMPLE_RATE: str = "input_sample_rate"
    BUFFER_SIZE: str = "buffer_size"
    DEADLINE_US: str = "deadline_us"
    MONITOR_TARGET: str = "monitor_target"
    MONITOR_ENABLED: str = "monitor_enabled"
