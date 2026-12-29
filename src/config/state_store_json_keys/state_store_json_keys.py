"""Canonical dictionary keys for sync status and hydration result payloads."""


class StateStoreJsonKeys:
    """Canonical dictionary keys for sync status and hydration result payloads."""

    STORAGE_LOCATION: str = "storage_location"
    ORIGIN: str = "origin"
    DIRTY: str = "dirty"
    LAST_SAVED_ISO: str = "last_saved_iso"
    REVISION: str = "revision"
    SAVE_COUNT: str = "save_count"
    WARNINGS: str = "warnings"
    NOTICE: str = "notice"
    RESOLVED_INPUT_INDEX: str = "resolved_input_device_index"
    INPUT_SAMPLE_RATE: str = "input_sample_rate"
    RESOLVED_BUFFER_SIZE: str = "buffer_size"
    NODES_APPLIED: str = "nodes_applied"
    ENGINE_APPLIED: str = "engine_applied"

