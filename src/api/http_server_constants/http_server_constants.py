"""Network, timeout, and static asset constants for the embedded HTTP server."""


class HttpServerConstants:
    """Network, timeout, and static path constants."""

    DEFAULT_HOST: str = "127.0.0.1"
    DEFAULT_PORT: int = 8765
    KEEP_ALIVE_TIMEOUT_SECONDS: float = 15.0
    SHUTDOWN_TIMEOUT_SECONDS: float = 2.0
    SERVER_THREAD_NAME: str = "ResonantAudioHttpServerThread"
    MOCKUP_REL_DIR: str = "frontend/webapp/dist"
    DEFAULT_INDEX_FILE: str = "index.html"
    HTTP_OK: int = 200
    HTTP_BAD_REQUEST: int = 400
    HTTP_NOT_FOUND: int = 404
    HTTP_METHOD_NOT_ALLOWED: int = 405
    HTTP_INTERNAL_ERROR: int = 500
    HEADER_CONTENT_LENGTH: str = "Content-Length"
