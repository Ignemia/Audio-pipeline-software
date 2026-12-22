"""Canonical JSON dictionary keys preventing inline string literals."""


class SettingsJsonKeys:
    """Canonical JSON dictionary keys for settings documents and updates."""

    SCHEMA_VERSION: str = "schema_version"
    APP_VERSION: str = "app_version"
    SAVED_AT_ISO: str = "saved_at_iso"
    GLOBAL: str = "global"
    NODES: str = "nodes"
    GRAPH: str = "graph"
    LAYOUT: str = "layout"
    UI: str = "ui"

    APP_MODE: str = "app_mode"
    ACTIVE_OVERARCHING: str = "active_overarching"
    HARDWARE_TIER: str = "hardware_tier"
    GAME_WARNING: str = "game_warning"
    USAGE_PROFILE: str = "usage_profile"
    PROFILE_ID: str = "id"
    PROFILE_TITLE: str = "title"
    PROFILE_TEXT: str = "text"
    PROFILE_ASKS_EARBUDS: str = "asks_for_earbuds"
    INPUT_DEVICE_NAME: str = "input_device_name"
    INPUT_DEVICE_HOST_API: str = "input_device_host_api"
    INPUT_DEVICE_INDEX: str = "input_device_index"
    MONITOR_DEVICE_NAME: str = "monitor_device_name"
    BUFFER_SIZE: str = "buffer_size"
    SAMPLE_RATE: str = "sample_rate"
    MASTER_OUTPUT_DEVICE: str = "master_output_device"
    MONITOR_OUTPUT_TARGET: str = "monitor_output_target"
    USER_VIRTUAL_OUTPUTS: str = "user_virtual_outputs"

    MIC_ALIAS: str = "mic"
    PHONES_ALIAS: str = "phones"
    BUFFER_ALIAS: str = "buffer"

    ENABLED: str = "enabled"
    BYPASSED: str = "bypassed"
    MODE: str = "mode"
    ACTIVE_PRESET: str = "active_preset"
    ACTIVE_PRESET_LEGACY: str = "_activePreset"
    PARAMS: str = "params"

    ACTIVE_NODES: str = "active_nodes"
    EDGES: str = "edges"
    AUDITION: str = "audition"
    SELECTED_NODE_IDS: str = "selected_node_ids"

    NODE_POSITIONS: str = "node_positions"
    X: str = "x"
    Y: str = "y"

    WINDOW_WIDTH: str = "window_width"
    WINDOW_HEIGHT: str = "window_height"
    WIDTH_ALIAS: str = "width"
    HEIGHT_ALIAS: str = "height"

