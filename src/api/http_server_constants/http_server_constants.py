"""Network, timeout, and static asset constants for the embedded HTTP server."""

from http import HTTPStatus


class HttpServerConstants:
    """Network, timeout, and static path constants."""

    DEFAULT_HOST: str = "127.0.0.1"
    DEFAULT_PORT: int = 8765
    MIN_PORT: int = 0  # the system picks a free port
    MAX_PORT: int = 65535
    KEEP_ALIVE_TIMEOUT_SECONDS: float = 15.0
    MIN_KEEP_ALIVE_TIMEOUT_SECONDS: float = 0.05
    REQUEST_TIMEOUT_SECONDS: float = 30.0  # a whole request, from its first bytes
    MAX_OPEN_CONNECTIONS: int = 64  # a page holds a few; the streams stay open
    SHUTDOWN_TIMEOUT_SECONDS: float = 2.0
    SERVER_THREAD_NAME: str = "SimplyVoiceHttpServerThread"
    WEBAPP_REL_DIR: str = "frontend/webapp/dist"
    DEFAULT_INDEX_FILE: str = "index.html"
    HTTP_OK: int = HTTPStatus.OK
    HTTP_FORBIDDEN: int = HTTPStatus.FORBIDDEN
    HTTP_SERVICE_UNAVAILABLE: int = HTTPStatus.SERVICE_UNAVAILABLE
    HTTP_NOT_FOUND: int = HTTPStatus.NOT_FOUND
    HTTP_INTERNAL_ERROR: int = HTTPStatus.INTERNAL_SERVER_ERROR
    HEADER_CONTENT_LENGTH: str = "Content-Length"
    MSG_FORBIDDEN: str = "Host or Origin not allowed"
