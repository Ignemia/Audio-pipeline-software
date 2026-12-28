"""Encapsulated route paths, status codes, body size limits, and error strings."""

from http import HTTPStatus


class ApiRouteConstants:
    """Encapsulated route paths, status codes, body size limits, and error strings."""

    API_PREFIX: str = "/api/"
    MAX_BODY_BYTES: int = 1_048_576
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
    ROUTE_MODEL_STATUS: str = "/api/models/silero"
    ROUTE_MODEL_DOWNLOAD: str = "/api/models/silero/download"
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
    MSG_PAYLOAD_TOO_LARGE: str = (
        f"JSON payload exceeds maximum {MAX_BODY_BYTES // 1_048_576} MiB limit"
    )
    MSG_JSON_OBJECT_REQUIRED: str = "JSON body root must be an object"
    MSG_MALFORMED_JSON: str = "Malformed JSON request payload"
    MSG_NON_FINITE_JSON: str = "JSON payload cannot contain NaN or Infinity"
    MSG_METHOD_NOT_ALLOWED: str = "HTTP method not allowed for this endpoint"
    MSG_ENDPOINT_NOT_FOUND: str = "API endpoint not found"
    NOT_FOUND_TOKEN: str = "not found"
    ROUTE_MODEL_PREFIX: str = "/api/models"
    ROUTE_MODELS: str = "/api/models"
    ROUTE_MODEL_BY_ID: str = "/api/models/<id>"
    ROUTE_MODEL_DOWNLOAD_BY_ID: str = "/api/models/<id>/download"
    ROUTE_DENOISE_STATUS: str = "/api/denoise/status"
    PARAM_MODEL_ID: str = "id"
