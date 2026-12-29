"""Keys of the denoise status answer."""


class DenoiseStatusKeys:
    """Read by the panel; the telemetry uses the same names behind a prefix."""

    HEALTH: str = "health"
    MESSAGE: str = "message"
    ENGINE: str = "engine"
    DEVICE: str = "device"
    DEVICE_NAME: str = "device_name"
    INFER_MS: str = "infer_ms"
    INFER_P99_MS: str = "infer_p99_ms"
    LATE_PERCENT: str = "late_percent"
    LATENCY_MS: str = "latency_ms"
    REDUCTION_DB: str = "reduction_db"
    ON_GAME_CARD: str = "on_game_card"
    GPU_PRIORITY: str = "gpu_priority"
    GPU_PRIORITY_MESSAGE: str = "gpu_priority_message"
    RESTART_PROBLEM: str = "restart_problem"
    RESTART_REQUIRED: str = "restart_required"
    ASLEEP: str = "asleep"
    SPEECH_GATE_FIRST: str = "speech_gate_first"
    # What the speed checks measured: a list of these.
    SPEED_RESULTS: str = "speed_results"
    MODEL: str = "model"
    P95_MS: str = "p95_ms"
