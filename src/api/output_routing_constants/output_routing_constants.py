"""Route, payload keys and messages for server-side output routing (Task 21-002A)."""


class OutputRoutingConstants:
    """Route, payload keys and messages for server-side output routing."""

    KEY_STATUS: str = "status"
    KEY_VIRTUAL_OUTPUTS: str = "virtual_outputs"
    KEY_IS_VIRTUAL: str = "is_virtual"
    KEY_VIRTUAL_SOURCE: str = "virtual_source"
    MSG_RETRIEVED: str = "Output routing retrieved"
    MSG_UPDATED: str = "Output routing updated"
    MSG_MONITOR_NOT_MOVED: str = "The monitor could not be moved to another output"
    MSG_EMPTY_PATCH: str = (
        "Provide master_output_device, monitor_output_target, monitor_device_name "
        "or user_virtual_outputs"
    )
    MSG_MONITOR_NAME_STR: str = "Field 'monitor_device_name' must be a string"
