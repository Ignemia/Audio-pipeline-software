"""OOP REST route definitions, regex path matching, and JSON dispatch router."""

import json
import re
from collections.abc import Callable
from enum import Enum
from pathlib import Path
from typing import Protocol

from src.dsp_core import ServiceResult, StatusCode


class IRecordingFileResolver(Protocol):
    """DIP/ISP protocol resolving validated WAV paths without importing controllers."""

    def resolve_audio_file(self, rec_id: str, track_name: str) -> ServiceResult[Path]:
        """Resolve validated WAV path for a recording track."""
        ...


class HttpMethod(Enum):
    """Supported HTTP verbs for REST API routing."""

    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    OPTIONS = "OPTIONS"


class ApiRouteConstants:
    """Encapsulated route paths, status codes, body size limits, and error strings."""

    API_PREFIX: str = "/api/"
    MAX_BODY_BYTES: int = 1_048_576
    HTTP_OK: int = 200
    HTTP_BAD_REQUEST: int = 400
    HTTP_NOT_FOUND: int = 404
    HTTP_METHOD_NOT_ALLOWED: int = 405
    HTTP_INTERNAL_ERROR: int = 500
    ROUTE_HEALTH: str = "/api/health"
    ROUTE_STATE: str = "/api/state"
    ROUTE_GLOBAL: str = "/api/global"
    ROUTE_MONITOR: str = "/api/monitor"
    ROUTE_DEVICES: str = "/api/devices"
    ROUTE_DEVICES_REFRESH: str = "/api/devices/refresh"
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
    MSG_PAYLOAD_TOO_LARGE: str = "JSON payload exceeds maximum 1 MiB limit"
    MSG_JSON_OBJECT_REQUIRED: str = "JSON body root must be an object"
    MSG_MALFORMED_JSON: str = "Malformed JSON request payload"
    MSG_NON_FINITE_JSON: str = "JSON payload cannot contain NaN or Infinity"
    MSG_METHOD_NOT_ALLOWED: str = "HTTP method not allowed for this endpoint"
    MSG_ENDPOINT_NOT_FOUND: str = "API endpoint not found"
    NOT_FOUND_TOKEN: str = "not found"


class HttpStatusMapper:
    """Maps domain ServiceResult status codes & messages into HTTP status integers."""

    @classmethod
    def map_status(cls, result: ServiceResult[dict[str, object]]) -> int:
        """Translate a ServiceResult into 200, 400, 404, or 500."""
        if result.m_is_ok():
            return ApiRouteConstants.HTTP_OK
        msg_lower = result.m_get_message().lower()
        if ApiRouteConstants.NOT_FOUND_TOKEN in msg_lower:
            return ApiRouteConstants.HTTP_NOT_FOUND
        if result.m_get_code() == StatusCode.INVALID_PARAMETER:
            return ApiRouteConstants.HTTP_BAD_REQUEST
        return ApiRouteConstants.HTTP_INTERNAL_ERROR


class ApiRoute:
    """Immutable route binding an HTTP verb, parameterized path regex, and controller callable."""

    def __init__(
        self,
        method: HttpMethod,
        template: str,
        handler: Callable[[dict[str, str], dict[str, object]], ServiceResult[dict[str, object]]],
    ) -> None:
        self._method: HttpMethod = method
        self._template: str = template.rstrip("/") or "/"
        self._handler: Callable[
            [dict[str, str], dict[str, object]],
            ServiceResult[dict[str, object]],
        ] = handler
        self._regex: re.Pattern[str] = self._compile_template(self._template)

    @classmethod
    def _compile_template(cls, template: str) -> re.Pattern[str]:
        """Convert '/api/nodes/<node_id>' into '^/api/nodes/(?P<node_id>[^/]+)$'."""
        parts: list[str] = []
        cursor = 0
        for match in re.finditer(r"<([A-Za-z_][A-Za-z0-9_]*)>", template):
            parts.append(re.escape(template[cursor : match.start()]))
            parts.append(f"(?P<{match.group(1)}>[^/]+)")
            cursor = match.end()
        parts.append(re.escape(template[cursor:]))
        return re.compile("^" + "".join(parts) + "$")

    def get_method(self) -> HttpMethod:
        """Return HTTP verb."""
        return self._method

    def get_template(self) -> str:
        """Return route template string."""
        return self._template

    def matches_path(self, clean_path: str) -> bool:
        """Return True if clean_path matches this route's path regex regardless of verb."""
        return self._regex.match(clean_path) is not None

    def match(self, method: HttpMethod, clean_path: str) -> dict[str, str] | None:
        """Return extracted path parameter dictionary if method and path match, else None."""
        if method != self._method:
            return None
        m = self._regex.match(clean_path)
        if m is None:
            return None
        return m.groupdict()

    def invoke(
        self,
        path_params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Execute bound controller handler and return its ServiceResult."""
        return self._handler(path_params, payload)


class ApiRouter:
    """Central REST route registry and dispatcher returning (http_status, response_dict)."""

    def __init__(self) -> None:
        self._routes: list[ApiRoute] = []

    def register_route(self, route: ApiRoute) -> bool:
        """Register an ApiRoute into the routing table."""
        self._routes.append(route)
        return True

    def get_route_count(self) -> int:
        """Return number of registered API routes."""
        return len(self._routes)

    def has_path(self, clean_path: str) -> bool:
        """Return True if any registered route matches clean_path under any HTTP method."""
        return any(route.matches_path(clean_path) for route in self._routes)

    @classmethod
    def _reject_non_finite_constant(cls, raw_token: str) -> object:
        """Reject non-standard NaN/Infinity JSON constants cleanly."""
        raise ValueError(f"{ApiRouteConstants.MSG_NON_FINITE_JSON}: {raw_token}")

    def _decode_json_body(
        self,
        method: HttpMethod,
        body_bytes: bytes,
    ) -> ServiceResult[dict[str, object]]:
        """Safely decode JSON object payloads for write methods."""
        if method not in (HttpMethod.POST, HttpMethod.PUT) or len(body_bytes) == 0:
            return ServiceResult.s_Ok({})
        if len(body_bytes) > ApiRouteConstants.MAX_BODY_BYTES:
            return ServiceResult.s_Err(
                ApiRouteConstants.MSG_PAYLOAD_TOO_LARGE,
                code=StatusCode.INVALID_PARAMETER,
            )
        try:
            decoded = json.loads(
                body_bytes.decode("utf-8"),
                parse_constant=self._reject_non_finite_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            return ServiceResult.s_Err(
                ApiRouteConstants.MSG_MALFORMED_JSON,
                code=StatusCode.INVALID_PARAMETER,
            )
        if not isinstance(decoded, dict):
            return ServiceResult.s_Err(
                ApiRouteConstants.MSG_JSON_OBJECT_REQUIRED,
                code=StatusCode.INVALID_PARAMETER,
            )
        return ServiceResult.s_Ok(decoded)

    def dispatch(
        self,
        method: HttpMethod,
        raw_path: str,
        body_bytes: bytes = b"",
    ) -> tuple[int, dict[str, object]]:
        """Match route, parse JSON payload, invoke controller, and map result to HTTP status."""
        clean_path = raw_path.split("?")[0].split("#")[0].rstrip("/") or "/"

        decode_res = self._decode_json_body(method, body_bytes)
        payload = decode_res.m_get_data()
        if decode_res.m_is_err() or payload is None:
            return (ApiRouteConstants.HTTP_BAD_REQUEST, decode_res.m_to_dict())

        for route in self._routes:
            params = route.match(method, clean_path)
            if params is not None:
                try:
                    res = route.invoke(params, payload)
                except Exception as exc:
                    err_res: ServiceResult[dict[str, object]] = ServiceResult.s_Err(
                        f"Unhandled API controller error: {exc}",
                        code=StatusCode.ERROR,
                    )
                    return (ApiRouteConstants.HTTP_INTERNAL_ERROR, err_res.m_to_dict())
                status_code = HttpStatusMapper.map_status(res)
                return (status_code, res.m_to_dict())

        if self.has_path(clean_path):
            err_405: ServiceResult[dict[str, object]] = ServiceResult.s_Err(
                ApiRouteConstants.MSG_METHOD_NOT_ALLOWED,
                code=StatusCode.ERROR,
            )
            return (ApiRouteConstants.HTTP_METHOD_NOT_ALLOWED, err_405.m_to_dict())

        err_404: ServiceResult[dict[str, object]] = ServiceResult.s_Err(
            f"{ApiRouteConstants.MSG_ENDPOINT_NOT_FOUND}: {clean_path}",
            code=StatusCode.ERROR,
        )
        return (ApiRouteConstants.HTTP_NOT_FOUND, err_404.m_to_dict())


__all__ = [
    "HttpMethod",
    "ApiRouteConstants",
    "HttpStatusMapper",
    "IRecordingFileResolver",
    "ApiRoute",
    "ApiRouter",
]
