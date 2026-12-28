"""Network, timeout, and static asset constants for the embedded HTTP server."""

from http import HTTPStatus


class HttpServerConstants:
    """Network, timeout, and static path constants."""

    DEFAULT_HOST: str = "127.0.0.1"
    DEFAULT_PORT: int = 8765
    KEEP_ALIVE_TIMEOUT_SECONDS: float = 15.0
    SHUTDOWN_TIMEOUT_SECONDS: float = 2.0
    SERVER_THREAD_NAME: str = "SimplyVoiceHttpServerThread"
    MOCKUP_REL_DIR: str = "frontend/webapp/dist"
    DEFAULT_INDEX_FILE: str = "index.html"
    HTTP_OK: int = HTTPStatus.OK
    HTTP_BAD_REQUEST: int = HTTPStatus.BAD_REQUEST
    HTTP_NOT_FOUND: int = HTTPStatus.NOT_FOUND
    HTTP_METHOD_NOT_ALLOWED: int = HTTPStatus.METHOD_NOT_ALLOWED
    HTTP_INTERNAL_ERROR: int = HTTPStatus.INTERNAL_SERVER_ERROR
    HEADER_CONTENT_LENGTH: str = "Content-Length"
