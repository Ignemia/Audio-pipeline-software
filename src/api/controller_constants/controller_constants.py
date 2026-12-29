"""Encapsulated controller error messages and status labels."""

from src.config import SettingsSchemaConstants, StateStoreConstants
from src.dsp_graph import AuditionConstants


class ControllerConstants:
    """Encapsulated controller error messages and status labels."""

    HEADER_CONTENT_DISPOSITION: str = "Content-Disposition"
    CONTENT_DISPOSITION_TEMPLATE: str = 'attachment; filename="{filename}"'
    WARNING_SEPARATOR: str = ". "
    WARN_OUTPUTS: str = StateStoreConstants.MSG_OUTPUTS_NOT_SET_UP
    WARN_SPEAKER_CAPTURE: str = "Speaker capture for echo cancelling could not be switched: {}"
    WARN_NOT_SAVED: str = "The change is in use, but it could not be saved: {}"
    MSG_HEALTHY: str = "Healthy"
    MSG_PROFILE_APPLIED: str = "Your microphone is set up"
    MSG_DENOISE_STATUS: str = "Denoise status"
    MSG_HARDWARE: str = "Hardware report"
    MSG_DEVICES_LISTED: str = "Devices listed"
    MSG_DEVICES_REFRESHED: str = "Devices refreshed"
    MSG_STATE_RETRIEVED: str = "State retrieved"
    MSG_MONITOR_UPDATED: str = "Browser monitoring updated"
    MSG_MONITOR_FLAG_REQ: str = (
        "The app was not told whether to switch listening on or off. Reload the page"
    )
    MSG_FLAG_NOT_BOOL: str = SettingsSchemaConstants.MSG_FLAG_NOT_BOOL
    MSG_DEVICE_ID_STR_REQ: str = "The app was not told which device to use. Choose it again"
    MSG_GRAPH_RETRIEVED: str = "Graph retrieved"
    MSG_EDGES_LIST_REQ: str = SettingsSchemaConstants.MSG_INVALID_EDGES_LIST
    MSG_EDGE_OBJ_REQ: str = "A connection between two filters is not valid. Reload the page"
    MSG_PARAMS_OBJ_REQ: str = "The new filter settings are not valid. Reload the page"
    MSG_AUDITION_STATE: str = "Audition state"
    MSG_AUDITION_ARG_REQ: str = "The app was not told which filter to listen to. Choose it again"
    MSG_AUDITION_UPDATED: str = AuditionConstants.MSG_AUDITION_UPDATED
    MSG_NODE_RETRIEVED: str = "Node retrieved"
    MSG_TELEMETRY_SNAPSHOT: str = "Telemetry snapshot"
    MSG_RECORDINGS_LISTED: str = "Recordings listed"
    MSG_SETTINGS_RETRIEVED: str = "Settings retrieved"
    MSG_LAYOUT_UPDATED: str = "Layout updated"
    MSG_LAYOUT_EMPTY: str = "There was nothing to save"
    MSG_INVALID_POSITIONS: str = SettingsSchemaConstants.MSG_INVALID_POSITION_MAP
    MSG_INVALID_ACTIVE_NODES: str = SettingsSchemaConstants.MSG_INVALID_ACTIVE_NODES
    MSG_INVALID_UI_OBJ: str = "The look of the page could not be saved. Reload the page"
    MSG_CAL_DURATION_NOT_NUMBER: str = "The measuring time must be a number"
    MSG_CAL_ENGINE_STOPPED: str = (
        "The sound is not running. Connect your microphone or choose another one in Settings, "
        "then measure again."
    )
    MSG_CAL_GATE_UNWIRED: str = (
        "The noise gate is not connected. Connect it, then measure again."
    )
    MSG_GATE_CAL_NOT_FOUND: str = "There is no noise gate to measure the room for"
