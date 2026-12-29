"""Keys of the hardware output status payloads."""


class OutputSinkJsonKeys:
    """Keys of the hardware output (master and monitor) status payloads."""

    DEVICE: str = "device"
    DEVICE_INDEX: str = "device_index"
    STATE: str = "state"
    MESSAGE: str = "message"
    DRIFT_PPM: str = "drift_ppm"
    FILL_MS: str = "fill_ms"
    DEVICE_LATENCY_MS: str = "device_latency_ms"
    UNDERRUNS: str = "underruns"
    OVERRUNS: str = "overruns"
    HARD_SKIPS: str = "hard_skips"
    DEVICE_HOLES: str = "device_holes"
    DROPPED_BLOCKS: str = "dropped_blocks"
    FAILED_BLOCKS: str = "failed_blocks"
    FAILED_CALLBACKS: str = "failed_callbacks"
    LAST_ERROR: str = "last_error"
    RETRYABLE: str = "retryable"
    MASTER: str = "master"
    MONITOR: str = "monitor"
