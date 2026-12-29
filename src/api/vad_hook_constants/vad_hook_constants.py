"""Routes, event names, timing and capacity constants of the VAD push-to-talk hook."""


class VadHookConstants:
    """Routes, event names, timing and capacity constants of the VAD hook (plan 13-003)."""

    ROUTE_VAD_STREAM: str = "/api/hooks/vad/stream"
    ROUTE_VAD_STATUS: str = "/api/hooks/vad/status"
    ROUTE_VAD_TEST: str = "/api/hooks/vad/test"
    POLL_MS: float = 2.0
    IDLE_POLL_MS: float = 50.0  # without a client: the states stay known, for a new one
    HEARTBEAT_S: float = 1.0
    CHANNEL_CAPACITY: int = 30
    MAX_CLIENTS: int = 8
    RETRY_MS: int = 500
    MAX_EVENTS_PER_POLL: int = 16
    EVENT_NAME: str = "vad"
    SNAPSHOT_EVENT_NAME: str = "snapshot"
    TEST_NODE_ID: str = "test"
    TEST_HOLD_MIN_MS: int = 0
    TEST_HOLD_MAX_MS: int = 5000
    TEST_HOLD_DEFAULT_MS: int = 500
    DRAIN_TIMEOUT_S: float = 0.5
    THREAD_NAME: str = "SimplyVoiceVadHookBroadcaster"
    KEY_ACTIVE: str = "active"
    KEY_CLIENTS: str = "clients"
    KEY_HOLD_MS: str = "hold_ms"
    KEY_HOLD_MS_ALIAS: str = "holdMs"
    MSG_POLL_FAILED: str = "The speech detection could not be read for the push-to-talk hook"
    MSG_STATUS: str = "VAD hook status"
    MSG_TEST_SENT: str = "Test edge broadcast"
    MSG_ACTIVE_BOOL: str = "active must be a boolean"
    MSG_HOLD_RANGE: str = (
        f"hold_ms must be an integer from {TEST_HOLD_MIN_MS} to {TEST_HOLD_MAX_MS}"
    )
    MSG_CAPACITY: str = "VAD hook client limit reached"
    MSG_UNAVAILABLE: str = "VAD hook unavailable"
