"""Canonical dictionary keys for sync status and hydration result payloads."""

from src.config.settings_import_constants import SettingsImportConstants


class StateStoreJsonKeys:
    """Canonical dictionary keys for sync status and hydration result payloads."""

    SETTINGS: str = "settings"
    SETTINGS_STATUS: str = "settings_status"
    HYDRATION: str = SettingsImportConstants.HYDRATION
    LIVE_APPLIED: str = SettingsImportConstants.LIVE_APPLIED
    PERSISTED: str = SettingsImportConstants.PERSISTED
    STORAGE_LOCATION: str = "storage_location"
    ORIGIN: str = "origin"
    DIRTY: str = "dirty"
    LAST_SAVED_ISO: str = "last_saved_iso"
    REVISION: str = "revision"
    SAVE_COUNT: str = "save_count"
    WARNINGS: str = "warnings"
    WARNING: str = "warning"  # what failed beside a change that is live; the page shows it
    NOTICE: str = "notice"
    RESOLVED_INPUT_INDEX: str = "resolved_input_device_index"
    INPUT_SAMPLE_RATE: str = "input_sample_rate"
    RESOLVED_BUFFER_SIZE: str = "buffer_size"
    NODES_APPLIED: str = "nodes_applied"
    ENGINE_APPLIED: str = "engine_applied"

