"""Embedded HTTP API server, static mockup GUI host, and live browser PCM audio stream server."""

import http.server
import json
import threading
import time
from enum import Enum
from pathlib import Path
from typing import Any, ClassVar

from src.api.audio_stream import AudioStreamConstants, BrowserAudioStreamService
from src.api.routes import (
    ApiRouteConstants,
    ApiRouter,
    HttpMethod,
    IRecordingFileResolver,
)
from src.dsp_core import ServiceResult, StatusCode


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
    HTTP_BAD_REQUEST: int = 400
    HTTP_NOT_FOUND: int = 404
    HTTP_METHOD_NOT_ALLOWED: int = 405
    HTTP_INTERNAL_ERROR: int = 500
    HEADER_CONTENT_LENGTH: str = "Content-Length"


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
        ".wav": "audio/wav",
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
    """HTTP request handler routing requests to static files, REST endpoints, and live PCM stream.
    """

    protocol_version = "HTTP/1.1"

    static_service: ClassVar[StaticAssetService | None] = None
    api_router: ClassVar[ApiRouter | None] = None
    browser_audio_stream: ClassVar[BrowserAudioStreamService | None] = None
    recording_controller: ClassVar[IRecordingFileResolver | None] = None
    shutdown_flag: ClassVar[threading.Event | None] = None

    def _read_request_body(self) -> bytes:
        """Read bounded request body bytes based on Content-Length header."""
        raw_len = self.headers.get(HttpServerConstants.HEADER_CONTENT_LENGTH, "0")
        try:
            content_length = max(0, int(raw_len))
        except ValueError:
            content_length = 0
        if content_length == 0:
            return b""
        capped = min(content_length, ApiRouteConstants.MAX_BODY_BYTES + 1)
        return self.rfile.read(capped)

    def _handle_api_dispatch(self, method: HttpMethod) -> bool:
        """Dispatch /api/* request through ApiRouter and emit JSON response."""
        if self.api_router is None:
            return self.send_json_response(
                HttpServerConstants.HTTP_NOT_FOUND,
                ServiceResult.s_Err("API router not initialized", StatusCode.ERROR).m_to_dict(),
            )
        body = self._read_request_body()
        status_code, payload = self.api_router.dispatch(method, self.path, body)
        return self.send_json_response(status_code=status_code, payload=payload)

    def _stream_browser_monitor_pcm(self) -> bool:
        """Stream live f32le PCM chunks over HTTP chunked transfer to browser Web Audio API."""
        stream_svc = self.browser_audio_stream
        if stream_svc is None:
            return self.send_json_response(
                HttpServerConstants.HTTP_NOT_FOUND,
                ServiceResult.s_Err("Browser monitor audio stream unavailable").m_to_dict(),
            )

        session_id = stream_svc.begin_session()
        try:
            self.send_response(HttpServerConstants.HTTP_OK)
            self.send_header("Content-Type", AudioStreamConstants.CONTENT_TYPE_PCM)
            self.send_header("Transfer-Encoding", "chunked")
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Connection", "close")
            for header_k, header_v in stream_svc.get_stream_headers().items():
                self.send_header(header_k, header_v)
            self.end_headers()
            self.close_connection = True

            while (
                self.shutdown_flag is None or not self.shutdown_flag.is_set()
            ) and stream_svc.is_session_current(session_id):
                if not stream_svc.has_chunk_ready():
                    time.sleep(AudioStreamConstants.IDLE_POLL_SECONDS)
                    continue
                pcm_bytes = stream_svc.read_pcm_chunk()
                chunk_hdr = f"{len(pcm_bytes):X}\r\n".encode("ascii")
                self.wfile.write(chunk_hdr + pcm_bytes + b"\r\n")
                self.wfile.flush()
                if stream_svc.is_muted_for_recording():
                    time.sleep(
                        float(stream_svc.get_chunk_frames()) / float(stream_svc.get_sample_rate())
                    )
            try:
                self.wfile.write(AudioStreamConstants.CHUNK_TERMINATOR)
                self.wfile.flush()
            except OSError:
                pass
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            return True
        finally:
            stream_svc.unregister_client()
        return True

    def _serve_recording_wav(self, clean_path: str) -> bool:
        """Serve GET /api/recordings/<rec_id>/audio/<track> as audio/wav with traversal guards."""
        if self.recording_controller is None:
            return self.send_json_response(
                HttpServerConstants.HTTP_NOT_FOUND,
                ServiceResult.s_Err("Recording service unavailable").m_to_dict(),
            )
        prefix = ApiRouteConstants.ROUTE_RECORDING_AUDIO_PREFIX
        segment = ApiRouteConstants.ROUTE_RECORDING_AUDIO_SEGMENT
        remainder = clean_path[len(prefix) :]
        parts = remainder.split(segment)
        if len(parts) != 2:
            return self.send_json_response(
                HttpServerConstants.HTTP_NOT_FOUND,
                ServiceResult.s_Err("Invalid recording audio path").m_to_dict(),
            )

        rec_id, track_name = parts[0], parts[1]
        res = self.recording_controller.resolve_audio_file(rec_id=rec_id, track_name=track_name)
        wav_path = res.m_get_data()
        if res.m_is_err() or wav_path is None:
            return self.send_json_response(
                HttpServerConstants.HTTP_NOT_FOUND,
                res.m_to_dict(),
            )
        try:
            wav_bytes = wav_path.read_bytes()
        except OSError:
            return self.send_json_response(
                HttpServerConstants.HTTP_INTERNAL_ERROR,
                ServiceResult.s_Err("Failed to read WAV recording").m_to_dict(),
            )
        return self.send_bytes_response(
            status_code=HttpServerConstants.HTTP_OK,
            content_type=MimeTypeCatalog.MIME_MAP[".wav"],
            data=wav_bytes,
        )

    def do_GET(self) -> bool:
        """Handle HTTP GET requests across PCM audio stream, WAV recordings, REST API, and static
        GUI.
        """
        clean_path = self.path.split("?")[0].split("#")[0].rstrip("/") or "/"

        if clean_path == AudioStreamConstants.ROUTE_MONITOR_STREAM:
            return self._stream_browser_monitor_pcm()

        if (
            clean_path.startswith(ApiRouteConstants.ROUTE_RECORDING_AUDIO_PREFIX)
            and ApiRouteConstants.ROUTE_RECORDING_AUDIO_SEGMENT in clean_path
        ):
            return self._serve_recording_wav(clean_path)

        if clean_path.startswith(ApiRouteConstants.API_PREFIX):
            return self._handle_api_dispatch(HttpMethod.GET)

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

    def do_POST(self) -> bool:
        """Handle HTTP POST REST requests."""
        return self._handle_api_dispatch(HttpMethod.POST)

    def do_PUT(self) -> bool:
        """Handle HTTP PUT REST requests."""
        return self._handle_api_dispatch(HttpMethod.PUT)

    def do_DELETE(self) -> bool:
        """Handle HTTP DELETE REST requests."""
        return self._handle_api_dispatch(HttpMethod.DELETE)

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
        self.send_header("Content-Length", "0")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()
        return True

    def send_bytes_response(self, status_code: int, content_type: str, data: bytes) -> bool:
        """Send a binary HTTP response with standard CORS and no-cache headers."""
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
        json_bytes = json.dumps(payload, indent=2).encode("utf-8")
        return self.send_bytes_response(
            status_code=status_code,
            content_type=MimeTypeCatalog.MIME_MAP[".json"],
            data=json_bytes,
        )

    def log_message(self, format: str, *args: Any) -> Any:  # noqa: A002
        """Custom logger suppressing verbose stdout socket logging."""
        _ = (format, args)
        return True


class HttpControlServerService:
    """Microservice managing embedded HTTP server lifecycle, socket binding, and daemon thread."""

    def __init__(
        self,
        host: str = HttpServerConstants.DEFAULT_HOST,
        port: int = HttpServerConstants.DEFAULT_PORT,
        mockup_dir: Path | None = None,
        api_router: ApiRouter | None = None,
        browser_audio_stream: BrowserAudioStreamService | None = None,
        recording_controller: IRecordingFileResolver | None = None,
    ) -> None:
        self._host: str = host
        self._port: int = port
        self._status: HttpServerStatus = HttpServerStatus.NOT_INITIATED

        if mockup_dir is None:
            repo_root = Path(__file__).resolve().parent.parent.parent
            self._mockup_dir: Path = repo_root / HttpServerConstants.MOCKUP_REL_DIR
        else:
            self._mockup_dir = mockup_dir.resolve()

        self._static_service: StaticAssetService = StaticAssetService(root_dir=self._mockup_dir)
        self._api_router: ApiRouter | None = api_router
        self._browser_audio_stream: BrowserAudioStreamService | None = browser_audio_stream
        self._recording_controller: IRecordingFileResolver | None = recording_controller
        self._shutdown_flag: threading.Event = threading.Event()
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

    def _create_bound_handler_class(self) -> type[ResonantHttpRequestHandler]:
        """Create an isolated handler subclass bound to this server instance's dependencies."""
        static_svc = self._static_service
        router = self._api_router
        audio_stream = self._browser_audio_stream
        rec_ctrl = self._recording_controller
        shut_flag = self._shutdown_flag

        class BoundResonantHandler(ResonantHttpRequestHandler):
            """Instance-scoped HTTP request handler."""

            static_service: ClassVar[StaticAssetService | None] = static_svc
            api_router: ClassVar[ApiRouter | None] = router
            browser_audio_stream: ClassVar[BrowserAudioStreamService | None] = audio_stream
            recording_controller: ClassVar[IRecordingFileResolver | None] = rec_ctrl
            shutdown_flag: ClassVar[threading.Event | None] = shut_flag

        return BoundResonantHandler

    def start(self) -> ServiceResult[bool]:
        """Bind port, configure handler, and launch server on a background daemon thread."""
        if self._status == HttpServerStatus.RUNNING:
            return ServiceResult.s_Ok(True, "Server is already running")

        self._status = HttpServerStatus.STARTING
        self._shutdown_flag.clear()

        try:
            handler_cls = self._create_bound_handler_class()
            self._server = http.server.ThreadingHTTPServer(
                (self._host, self._port),
                handler_cls,
            )
            self._server.daemon_threads = True

            self._thread = threading.Thread(
                target=self._server.serve_forever,
                name=HttpServerConstants.SERVER_THREAD_NAME,
                daemon=True,
            )
            self._thread.start()

            self._status = HttpServerStatus.RUNNING
            return ServiceResult.s_Ok(
                True,
                f"HTTP Server successfully started at {self.get_server_url()} "
                f"serving {self._mockup_dir}",
            )

        except OSError as exc:
            self._status = HttpServerStatus.ERROR
            return ServiceResult.s_Err(
                f"Failed to start HTTP server on {self._host}:{self._port}: {exc}",
                code=StatusCode.ERROR,
                data=False,
            )

    def stop(self) -> ServiceResult[bool]:
        """Gracefully shut down server, abort active audio streams, close sockets, and join thread.
        """
        if self._server is None or self._status != HttpServerStatus.RUNNING:
            self._status = HttpServerStatus.STOPPED
            return ServiceResult.s_Ok(True, "Server is not running")

        self._status = HttpServerStatus.STOPPING
        self._shutdown_flag.set()

        try:
            self._server.shutdown()
            self._server.server_close()

            if self._thread is not None and self._thread.is_alive():
                self._thread.join(timeout=HttpServerConstants.SHUTDOWN_TIMEOUT_SECONDS)

            self._server = None
            self._thread = None
            self._status = HttpServerStatus.STOPPED
            return ServiceResult.s_Ok(True, "HTTP Server successfully stopped")

        except Exception as exc:
            self._status = HttpServerStatus.ERROR
            return ServiceResult.s_Err(
                f"Error during HTTP server shutdown: {exc}",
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
