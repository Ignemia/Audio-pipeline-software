"""Network, timeout, and static asset constants for the embedded HTTP server."""

from http import HTTPStatus
from typing import ClassVar


class HttpServerConstants:
    """Network, timeout, and static path constants."""

    DEFAULT_HOST: str = "127.0.0.1"
    DEFAULT_PORT: int = 8765
    MIN_PORT: int = 0  # the system picks a free port
    MAX_PORT: int = 65535
    KEEP_ALIVE_TIMEOUT_SECONDS: float = 15.0
    MIN_KEEP_ALIVE_TIMEOUT_SECONDS: float = 0.05
    REQUEST_TIMEOUT_SECONDS: float = 30.0  # a whole request, from its first bytes
    MAX_DISCARDED_BODY_BYTES: int = 16 * 1_048_576  # read and forgotten before a refusal
    DISCARD_PIECE_BYTES: int = 65_536
    MAX_OPEN_CONNECTIONS: int = 64  # a page holds a few; the streams stay open
    SHUTDOWN_TIMEOUT_SECONDS: float = 2.0
    REQUEST_DRAIN_TIMEOUT_SECONDS: float = 5.0  # a device scan takes seconds
    SERVER_THREAD_NAME: str = "SimplyVoiceHttpServerThread"
    WEBAPP_REL_DIR: str = "frontend/webapp/dist"
    DEFAULT_INDEX_FILE: str = "index.html"
    HTTP_OK: int = HTTPStatus.OK
    HTTP_BAD_REQUEST: int = HTTPStatus.BAD_REQUEST
    HTTP_REQUEST_TIMEOUT: int = HTTPStatus.REQUEST_TIMEOUT
    HTTP_LENGTH_REQUIRED: int = HTTPStatus.LENGTH_REQUIRED
    HTTP_FORBIDDEN: int = HTTPStatus.FORBIDDEN
    HTTP_SERVICE_UNAVAILABLE: int = HTTPStatus.SERVICE_UNAVAILABLE
    HTTP_NOT_FOUND: int = HTTPStatus.NOT_FOUND
    HTTP_INTERNAL_ERROR: int = HTTPStatus.INTERNAL_SERVER_ERROR
    HEADER_CONTENT_LENGTH: str = "Content-Length"
    HEADER_CONTENT_TYPE: str = "Content-Type"
    HEADER_CACHE_CONTROL: str = "Cache-Control"
    HEADER_CONNECTION: str = "Connection"
    HEADER_TRANSFER_ENCODING: str = "Transfer-Encoding"
    HEADER_ACCEL_BUFFERING: str = "X-Accel-Buffering"
    HEADER_ALLOW: str = "Allow"
    HEADER_HOST: str = "Host"
    HEADER_ORIGIN: str = "Origin"
    HEADER_FETCH_SITE: str = "Sec-Fetch-Site"
    CACHE_POLICY_NONE: str = "no-cache, no-store, must-revalidate"
    CONNECTION_CLOSE: str = "close"
    TRANSFER_CHUNKED: str = "chunked"
    ACCEL_BUFFERING_OFF: str = "no"
    BODY_PROBLEMS: ClassVar[dict[int, str]] = {  # why a request body cannot be used
        HTTP_BAD_REQUEST: "The request arrived damaged or incomplete",
        HTTP_REQUEST_TIMEOUT: "The request did not arrive in time",
        HTTP_LENGTH_REQUIRED: "The request must state its length (Content-Length)",
    }
    SAFETY_HEADERS: tuple[tuple[str, str], ...] = (  # of every answer
        ("Content-Security-Policy", "frame-ancestors 'none'"),
        ("X-Content-Type-Options", "nosniff"),
    )
    MSG_STOPPING: str = "The app is closing"
    MSG_CONNECTIONS_FULL: str = "A connection was refused: all connection slots are taken"
    MSG_REQUEST_STILL_RUNS: str = "A request was still in progress when the HTTP server stopped"
    MSG_ANSWER_NOT_JSON: str = "The app could not put its answer together"
    MSG_FORBIDDEN: str = "Host or Origin not allowed"
    MSG_NO_API_ROUTER: str = "API router not initialized"
    MSG_NO_MONITOR_STREAM: str = "Browser monitor audio stream unavailable"
    MSG_NO_RECORDINGS: str = "Recording service unavailable"
    MSG_BAD_AUDIO_PATH: str = "Invalid recording audio path"
    MSG_WAV_UNREADABLE: str = "Failed to read WAV recording"
    MSG_NO_STATIC_SERVICE: str = "Static service uninitialized"
    MSG_RESOURCE_NOT_FOUND: str = "Resource not found: {path}"
    MSG_FILE_UNREADABLE: str = "Failed to read file"
    MSG_STREAM_NOT_STARTED: str = "An event stream could not be started: {route}"
    MSG_STREAM_NOT_STOPPED: str = "An event stream was still busy when the HTTP server stopped"
    MSG_THREAD_NOT_STOPPED: str = "The HTTP server thread was still busy when the server stopped"
    MSG_ALREADY_RUNNING: str = "Server is already running"
    MSG_STARTED: str = "HTTP Server successfully started at {url} serving {directory}"
    MSG_PORT_IN_USE: str = (
        "Port {port} is already in use. Simply Voice may be running already: look at {url}, stop "
        "it first, or start this one on another port (-w <port>)"
    )
    MSG_NOT_RUNNING: str = "Server is not running"
    MSG_STOPPED: str = "HTTP Server successfully stopped"
