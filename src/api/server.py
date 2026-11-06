"""Embedded HTTP API server and static mockup GUI host for ResonantAudio."""

from enum import Enum
import http.server
from pathlib import Path
import threading
from typing import ClassVar
from src.dsp.base import ServiceResult, StatusCode


class HttpServerStatus(Enum):
    """Lifecycle states of the HTTP server daemon."""

    NOT_INITIATED = "NOT_INITIATED"
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"
    ERROR = "ERROR"


class HttpServerConstants:
    """Network, timeout, and static path constants."""

    DEFAULT_HOST: str = "127.0.0.1"
    DEFAULT_PORT: int = 8765
    SHUTDOWN_TIMEOUT_SECONDS: float = 2.0
    SERVER_THREAD_NAME: str = "ResonantAudioHttpServerThread"
    MOCKUP_REL_DIR: str = "design/mockup"
    DEFAULT_INDEX_FILE: str = "index.html"
    HTTP_OK: int = 200
    HTTP_NOT_FOUND: int = 404
    HTTP_METHOD_NOT_ALLOWED: int = 405
    HTTP_INTERNAL_ERROR: int = 500


class MimeTypeCatalog:
    """Authoritative mapping of file extensions to HTTP MIME types."""

    MIME_MAP: ClassVar[dict[str, str]] = {
        ".html": "text/html; charset=utf-8",
        ".htm": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".ico": "image/x-icon",
        ".wasm": "application/wasm",
    }
    DEFAULT_MIME: str = "application/octet-stream"

    @classmethod
    def get_mime_for_extension(cls, extension: str) -> str:
        """Return MIME Content-Type string for given extension (e.g. '.html')."""
        return cls.MIME_MAP.get(extension.lower(), cls.DEFAULT_MIME)


class StaticAssetService:
    """Resolves, sanitizes, and reads static assets from design/mockup/."""

    def __init__(self, root_dir: Path) -> None:
        self._root_dir: Path = root_dir.resolve()

    def get_root_dir(self) -> Path:
        """Return the resolved root directory."""
        return self._root_dir

    def resolve_asset_path(self, url_path: str) -> Path | None:
        """Sanitize url_path and resolve to an absolute path within root_dir, or return None."""
        clean_path = url_path.split("?")[0].split("#")[0].strip()
        if clean_path in ("", "/"):
            clean_path = HttpServerConstants.DEFAULT_INDEX_FILE

        rel_path = clean_path.lstrip("/\\")
        candidate = (self._root_dir / rel_path).resolve()

        # Security check: Ensure candidate path resides within root_dir and is a file
        try:
            if candidate.is_relative_to(self._root_dir) and candidate.is_file():
                return candidate
        except (ValueError, OSError):
            return None

        return None

    def read_asset_bytes(self, asset_path: Path) -> bytes | None:
        """Read and return asset binary content, or None on error."""
        try:
            return asset_path.read_bytes()
        except OSError:
            return None

    def get_mime_type(self, asset_path: Path) -> str:
        """Return authoritative MIME type based on file suffix."""
        return MimeTypeCatalog.get_mime_for_extension(asset_path.suffix)

    def asset_exists(self, url_path: str) -> bool:
        """Check whether an asset exists without loading its contents."""
        return self.resolve_asset_path(url_path) is not None


class ResonantHttpRequestHandler(http.server.BaseHTTPRequestHandler):
    """HTTP request handler routing requests to static files and REST endpoints."""

    # Bound by HttpControlServerService before server activation
    static_service: ClassVar[StaticAssetService | None] = None

    def do_GET(self) -> bool:
        """Handle HTTP GET requests."""
        if self.static_service is None:
            self.send_error(HttpServerConstants.HTTP_INTERNAL_ERROR, "Static service uninitialized")
            return False

        asset_path = self.static_service.resolve_asset_path(self.path)
        if asset_path is None:
            self.send_error(HttpServerConstants.HTTP_NOT_FOUND, f"Resource not found: {self.path}")
            return False

        content_bytes = self.static_service.read_asset_bytes(asset_path)
        if content_bytes is None:
            self.send_error(HttpServerConstants.HTTP_INTERNAL_ERROR, "Failed to read file")
            return False

        mime_type = self.static_service.get_mime_type(asset_path)
        return self.send_bytes_response(
            status_code=HttpServerConstants.HTTP_OK,
            content_type=mime_type,
            data=content_bytes,
        )

    def do_HEAD(self) -> bool:
        """Handle HTTP HEAD requests."""
        if self.static_service is None:
            self.send_error(HttpServerConstants.HTTP_INTERNAL_ERROR, "Static service uninitialized")
            return False

        asset_path = self.static_service.resolve_asset_path(self.path)
        if asset_path is None:
            self.send_error(HttpServerConstants.HTTP_NOT_FOUND, f"Resource not found: {self.path}")
            return False

        mime_type = self.static_service.get_mime_type(asset_path)
        self.send_response(HttpServerConstants.HTTP_OK)
        self.send_header("Content-Type", mime_type)
        self.send_header("Content-Length", str(asset_path.stat().st_size))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        return True

    def do_OPTIONS(self) -> bool:
        """Handle CORS pre-flight requests."""
        self.send_response(HttpServerConstants.HTTP_OK)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()
        return True

    def send_bytes_response(self, status_code: int, content_type: str, data: bytes) -> bool:
        """Send a binary HTTP response with standard headers."""
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.end_headers()
        self.wfile.write(data)
        return True

    def send_json_response(self, status_code: int, payload: dict[str, object]) -> bool:
        """Send a JSON HTTP response."""
        import json

        json_bytes = json.dumps(payload, indent=2).encode("utf-8")
        return self.send_bytes_response(
            status_code=status_code,
            content_type=MimeTypeCatalog.MIME_MAP[".json"],
            data=json_bytes,
        )

    def log_message(self, format: str, *args: object) -> bool:
        """Custom logger suppressing verbose stdout socket logging."""
        # Suppress standard BaseHTTPRequestHandler console noise
        return True


class HttpControlServerService:
    """Microservice managing embedded HTTP server lifecycle, socket binding, and daemon thread."""

    def __init__(
        self,
        host: str = HttpServerConstants.DEFAULT_HOST,
        port: int = HttpServerConstants.DEFAULT_PORT,
        mockup_dir: Path | None = None,
    ) -> None:
        self._host: str = host
        self._port: int = port
        self._status: HttpServerStatus = HttpServerStatus.NOT_INITIATED

        if mockup_dir is None:
            # Resolve default repository root / design / mockup
            repo_root = Path(__file__).resolve().parent.parent.parent
            self._mockup_dir: Path = repo_root / HttpServerConstants.MOCKUP_REL_DIR
        else:
            self._mockup_dir = mockup_dir.resolve()

        self._static_service: StaticAssetService = StaticAssetService(root_dir=self._mockup_dir)
        self._server: http.server.ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def get_host(self) -> str:
        """Return server host IP."""
        return self._host

    def get_port(self) -> int:
        """Return server listening port."""
        return self._port

    def get_status(self) -> HttpServerStatus:
        """Return current server lifecycle status."""
        return self._status

    def is_running(self) -> bool:
        """Return True if server is in RUNNING state."""
        return self._status == HttpServerStatus.RUNNING

    def get_server_url(self) -> str:
        """Return complete HTTP base URL."""
        return f"http://{self._host}:{self._port}"

    def get_static_service(self) -> StaticAssetService:
        """Return static asset service."""
        return self._static_service

    def start(self) -> ServiceResult[bool]:
        """Bind port, configure handler, and launch server on a background daemon thread."""
        if self._status == HttpServerStatus.RUNNING:
            return ServiceResult.ok(True, "Server is already running")

        self._status = HttpServerStatus.STARTING

        try:
            # Wire static service dependency into handler class
            ResonantHttpRequestHandler.static_service = self._static_service

            # Create ThreadingHTTPServer socket
            self._server = http.server.ThreadingHTTPServer(
                (self._host, self._port),
                ResonantHttpRequestHandler,
            )

            # Spawn daemon worker thread
            self._thread = threading.Thread(
                target=self._server.serve_forever,
                name=HttpServerConstants.SERVER_THREAD_NAME,
                daemon=True,
            )
            self._thread.start()

            self._status = HttpServerStatus.RUNNING
            return ServiceResult.ok(
                True,
                f"HTTP Server successfully started at {self.get_server_url()} serving {self._mockup_dir}",
            )

        except OSError as e:
            self._status = HttpServerStatus.ERROR
            return ServiceResult.err(
                f"Failed to start HTTP server on {self._host}:{self._port}: {e}",
                code=StatusCode.ERROR,
                data=False,
            )

    def stop(self) -> ServiceResult[bool]:
        """Gracefully shut down server, close sockets, and join worker thread."""
        if self._server is None or self._status != HttpServerStatus.RUNNING:
            self._status = HttpServerStatus.STOPPED
            return ServiceResult.ok(True, "Server is not running")

        self._status = HttpServerStatus.STOPPING

        try:
            self._server.shutdown()
            self._server.server_close()

            if self._thread is not None and self._thread.is_alive():
                self._thread.join(timeout=HttpServerConstants.SHUTDOWN_TIMEOUT_SECONDS)

            self._server = None
            self._thread = None
            self._status = HttpServerStatus.STOPPED
            return ServiceResult.ok(True, "HTTP Server successfully stopped")

        except Exception as e:
            self._status = HttpServerStatus.ERROR
            return ServiceResult.err(
                f"Error during HTTP server shutdown: {e}",
                code=StatusCode.ERROR,
                data=False,
            )


__all__ = [
    "HttpServerStatus",
    "HttpServerConstants",
    "MimeTypeCatalog",
    "StaticAssetService",
    "ResonantHttpRequestHandler",
    "HttpControlServerService",
]
