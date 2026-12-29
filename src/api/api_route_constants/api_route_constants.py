"""Encapsulated route paths, status codes, body size limits, and error strings."""

from http import HTTPStatus

from src.dsp_core import DspBaseConstants


class ApiRouteConstants:
    """Encapsulated route paths, status codes, body size limits, and error strings."""

    API_PREFIX: str = "/api/"
    MAX_BODY_MB: int = 1
    MAX_BODY_BYTES: int = MAX_BODY_MB * DspBaseConstants.BYTES_PER_MB
    HTTP_OK: int = HTTPStatus.OK
    HTTP_BAD_REQUEST: int = HTTPStatus.BAD_REQUEST
    HTTP_NOT_FOUND: int = HTTPStatus.NOT_FOUND
    HTTP_CONFLICT: int = HTTPStatus.CONFLICT
    HTTP_METHOD_NOT_ALLOWED: int = HTTPStatus.METHOD_NOT_ALLOWED
    HTTP_INTERNAL_ERROR: int = HTTPStatus.INTERNAL_SERVER_ERROR
    ROUTE_HEALTH: str = "/api/health"
    ROUTE_STATE: str = "/api/state"
    ROUTE_GLOBAL: str = "/api/global"
    ROUTE_MONITOR: str = "/api/monitor"
    ROUTE_DEVICES: str = "/api/devices"
    ROUTE_DEVICES_REFRESH: str = "/api/devices/refresh"
    ROUTE_OUTPUT_ROUTING: str = "/api/output-routing"
    ROUTE_AUDIO_LOOPBACK: str = "/api/audio/loopback"
    ROUTE_GRAPH: str = "/api/graph"
    ROUTE_GRAPH_EDGES: str = "/api/graph/edges"
    ROUTE_AUDITION: str = "/api/audition"
    ROUTE_NODE: str = "/api/nodes/<node_id>"
    ROUTE_GATE_CALIBRATE: str = "/api/nodes/gate/calibrate"
    ROUTE_TELEMETRY_SNAPSHOT: str = "/api/telemetry/snapshot"
    ROUTE_RECORDINGS: str = "/api/recordings"
    ROUTE_RECORDINGS_START: str = "/api/recordings/start"
    ROUTE_RECORDINGS_STOP: str = "/api/recordings/stop"
    ROUTE_RECORDING_ITEM: str = "/api/recordings/<rec_id>"
    ROUTE_RECORDING_AUDIO_PREFIX: str = "/api/recordings/"
    ROUTE_RECORDING_AUDIO_SEGMENT: str = "/audio/"
    ROUTE_SETTINGS: str = "/api/settings"
    ROUTE_SETTINGS_SAVE: str = "/api/settings/save"
    ROUTE_SETTINGS_RESET: str = "/api/settings/reset"
    ROUTE_SETTINGS_EXPORT: str = "/api/settings/export"
    ROUTE_SETTINGS_IMPORT: str = "/api/settings/import"
    ROUTE_LAYOUT: str = "/api/layout"
    ROUTE_PROFILES: str = "/api/profiles"
    ROUTE_PROFILES_APPLY: str = "/api/profiles/apply"
    ROUTE_EQ_PRESETS: str = "/api/eq/presets"
    ROUTE_EQ_PRESET_ITEM: str = "/api/eq/presets/<preset_id>"
    PARAM_PRESET_ID: str = "preset_id"
    PARAM_REC_ID: str = "rec_id"
    MSG_PAYLOAD_TOO_LARGE: str = (
        f"This is too much data; at most {MAX_BODY_MB} MB are allowed"
    )
    MSG_JSON_OBJECT_REQUIRED: str = "The app did not understand the request. Reload the page"
    MSG_MALFORMED_JSON: str = "The request arrived damaged. Reload the page and try again"
    MSG_NON_FINITE_JSON: str = "The request contains a number that is not valid"
    MSG_METHOD_NOT_ALLOWED: str = "The app cannot do this. Reload the page"
    MSG_ENDPOINT_NOT_FOUND: str = "The app does not know this request. Reload the page"
    ROUTE_MODELS: str = "/api/models"
    ROUTE_MODEL_BY_ID: str = "/api/models/<id>"
    ROUTE_MODEL_DOWNLOAD_BY_ID: str = "/api/models/<id>/download"
    ROUTE_MODEL_CANCEL_BY_ID: str = "/api/models/<id>/cancel"
    ROUTE_DENOISE_STATUS: str = "/api/denoise/status"
    ROUTE_HARDWARE: str = "/api/hardware"
    PARAM_MODEL_ID: str = "id"
