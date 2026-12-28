"""Route, payload keys and messages for server-side output routing (Task 21-002A)."""


class OutputRoutingConstants:
    """Route, payload keys and messages for server-side output routing."""

    KEY_STATUS: str = "status"
    KEY_VIRTUAL_OUTPUTS: str = "virtual_outputs"
    KEY_IS_VIRTUAL: str = "is_virtual"
    KEY_VIRTUAL_SOURCE: str = "virtual_source"
    MSG_RETRIEVED: str = "Output routing retrieved"
    MSG_UPDATED: str = "Output routing updated"
    MSG_EMPTY_PATCH: str = (
        "Provide master_output_device, monitor_output_target, monitor_device_name "
        "or user_virtual_outputs"
    )
    MSG_MONITOR_NAME_STR: str = "Field 'monitor_device_name' must be a string"
    RECONNECT_BASE_INTERVAL_S: float = 2.0
    RECONNECT_MAX_INTERVAL_S: float = 30.0
    RECONNECT_MIN_INTERVAL_S: float = 0.01
    RECONNECT_BACKOFF_FACTOR: float = 2.0
    RECONNECT_THREAD_NAME: str = "output-reconnect"
    RECONNECT_STOP_TIMEOUT_S: float = 2.0
