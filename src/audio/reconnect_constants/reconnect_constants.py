"""Backoff bounds, stop timeout and default thread name of a reconnect supervisor."""


class ReconnectConstants:
    """Backoff bounds, stop timeout and default thread name of a reconnect supervisor."""

    BASE_INTERVAL_S: float = 2.0
    MAX_INTERVAL_S: float = 30.0
    MIN_INTERVAL_S: float = 0.01
    BACKOFF_FACTOR: float = 2.0
    OUTPUT_THREAD_NAME: str = "output-reconnect"
    STOP_TIMEOUT_S: float = 2.0
    MSG_PASS_FAILED: str = "Looking after the audio devices failed"
