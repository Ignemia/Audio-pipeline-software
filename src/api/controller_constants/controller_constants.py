"""Encapsulated controller error messages and status labels."""

from src.config import SettingsJsonKeys, SettingsSchemaConstants


class ControllerConstants:
    """Encapsulated controller error messages and status labels."""

    # What AudioEngineService.m_reconfigure takes from the global settings.
    ENGINE_SETTINGS: tuple[str, ...] = (
        SettingsJsonKeys.INPUT_DEVICE_NAME,
        SettingsJsonKeys.INPUT_DEVICE_HOST_API,
        SettingsJsonKeys.INPUT_DEVICE_INDEX,
        SettingsJsonKeys.BUFFER_SIZE,
        SettingsJsonKeys.SAMPLE_RATE,
        SettingsJsonKeys.MONITOR_OUTPUT_TARGET,
    )
    HEADER_CONTENT_DISPOSITION: str = "Content-Disposition"
    CONTENT_DISPOSITION_TEMPLATE: str = 'attachment; filename="{filename}"'
    WARNING_SEPARATOR: str = ". "
    WARN_OUTPUTS: str = "The output devices could not be set up again"
    WARN_SPEAKER_CAPTURE: str = "Speaker capture for echo cancelling could not be switched: {}"
    WARN_NOT_REVERTED: str = "The former audio settings could not be restored: {}"
    MSG_HEALTHY: str = "Healthy"
    MSG_PROFILE_APPLIED: str = "Your microphone is set up"
    MSG_DENOISE_STATUS: str = "Denoise status"
    MSG_DEVICES_LISTED: str = "Devices listed"
    MSG_DEVICES_REFRESHED: str = "Devices refreshed"
    MSG_STATE_RETRIEVED: str = "State retrieved"
    MSG_MIC_NOT_FOUND: str = "Microphone '{mic}' was not found"
    MSG_GLOBAL_UPDATED: str = "Global settings updated"
    MSG_MONITOR_UPDATED: str = "Browser monitoring updated"
    MSG_MONITOR_FLAG_REQ: str = "Boolean field 'enabled' is required"
    MSG_FLAG_NOT_BOOL: str = "Field '{field}' must be true or false"
    MSG_DEVICE_ID_STR_REQ: str = "Field 'device_id' must be a string"
    MSG_GRAPH_RETRIEVED: str = "Graph retrieved"
    MSG_EDGES_LIST_REQ: str = "Field 'edges' must be a list of edge objects"
    MSG_EDGE_OBJ_REQ: str = "Each edge entry must be a JSON object"
    MSG_PARAMS_OBJ_REQ: str = "Field 'params' must be a JSON object"
    MSG_AUDITION_STATE: str = "Audition state"
    MSG_AUDITION_ARG_REQ: str = "Provide 'selected_node_ids' (list) or 'node_id' (str)"
    MSG_AUDITION_UPDATED: str = "Audition selection updated"
    MSG_NODE_RETRIEVED: str = "Node retrieved"
    MSG_TELEMETRY_SNAPSHOT: str = "Telemetry snapshot"
    MSG_RECORDINGS_LISTED: str = "Recordings listed"
    MSG_SETTINGS_RETRIEVED: str = "Settings retrieved"
    MSG_LAYOUT_UPDATED: str = "Layout updated"
    MSG_LAYOUT_EMPTY: str = "Provide at least one of 'node_positions', 'active_nodes', or 'ui'"
    MSG_INVALID_POSITIONS: str = SettingsSchemaConstants.MSG_INVALID_POSITION_MAP
    MSG_INVALID_ACTIVE_NODES: str = "Field 'active_nodes' must be a list of node IDs"
    MSG_INVALID_UI_OBJ: str = "Field 'ui' must be an object"
    MSG_GRAPH_CYCLE_IN_SETTINGS: str = "Settings graph contains a feedback cycle"
    MSG_INVALID_NODE_PARAM_IN_SETTINGS: str = "Invalid parameter value for node"
    MSG_SELF_LOOP_IN_SETTINGS: str = "Settings graph cannot contain self-loop edges"
    MSG_CAL_DURATION_NOT_NUMBER: str = "Room calibration duration_ms must be a number"
    MSG_CAL_ENGINE_STOPPED: str = "The audio is stopped. Start it, then calibrate the room."
    MSG_CAL_GATE_UNWIRED: str = "The noise gate is not wired into the chain."
    MSG_GATE_CAL_NOT_FOUND: str = "Noise Gate node not found or invalid"
