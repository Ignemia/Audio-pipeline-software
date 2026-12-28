"""Embedded HTTP server lifecycle manager, socket binding, and daemon thread."""

import http.server
import threading
from pathlib import Path
from typing import cast

from src.api.api_router import ApiRouter
from src.api.browser_audio_stream_service import BrowserAudioStreamService
from src.api.enums import HttpServerStatus
from src.api.host_origin_guard import HostOriginGuard
from src.api.http_server_constants import HttpServerConstants
from src.api.i_recording_file_resolver import IRecordingFileResolver
from src.api.simply_voice_http_request_handler import SimplyVoiceHttpRequestHandler
from src.api.spectrum_stream_service import SpectrumStreamService
from src.api.static_asset_service import StaticAssetService
from src.api.telemetry_stream_service import TelemetryStreamService
from src.api.vad_hook_broadcaster_service import VadHookBroadcasterService
from src.common import RepositoryRoot
from src.dsp_core import ServiceResult, StatusCode


class HttpControlServerService:
    """Microservice managing embedded HTTP server lifecycle, socket binding, and daemon thread."""

    def __init__(
        self,
        host: str = HttpServerConstants.DEFAULT_HOST,
        port: int = HttpServerConstants.DEFAULT_PORT,
        webapp_dir: Path | None = None,
        api_router: ApiRouter | None = None,
        browser_audio_stream: BrowserAudioStreamService | None = None,
        recording_controller: IRecordingFileResolver | None = None,
        keep_alive_timeout_s: float = HttpServerConstants.KEEP_ALIVE_TIMEOUT_SECONDS,
        telemetry_stream: TelemetryStreamService | None = None,
        origin_guard: HostOriginGuard | None = None,
        vad_hook: VadHookBroadcasterService | None = None,
        spectrum_stream: SpectrumStreamService | None = None,
    ) -> None:
        """Configure bind address, static root, router, PCM and telemetry streams, and guard."""
        try:
            self.__m_host: str = host
            self.__m_port: int = port
            self.__m_status: HttpServerStatus = HttpServerStatus.NOT_INITIATED

            if webapp_dir is None:
                self.__m_webapp_dir: Path = (
                    RepositoryRoot.s_Find() / HttpServerConstants.WEBAPP_REL_DIR
                )
            else:
                self.__m_webapp_dir = webapp_dir.resolve()

            self.__m_static_service: StaticAssetService = StaticAssetService(
                root_dir=self.__m_webapp_dir
            )
            self.__m_api_router: ApiRouter | None = api_router
            self.__m_browser_audio_stream: BrowserAudioStreamService | None = browser_audio_stream
            self.__m_recording_controller: IRecordingFileResolver | None = recording_controller
            self.__m_keep_alive_timeout_s: float = max(
                HttpServerConstants.MIN_KEEP_ALIVE_TIMEOUT_SECONDS, float(keep_alive_timeout_s)
            )
            self.__m_telemetry_stream: TelemetryStreamService | None = telemetry_stream
            self.__m_origin_guard: HostOriginGuard | None = origin_guard
            self.__m_vad_hook: VadHookBroadcasterService | None = vad_hook
            self.__m_spectrum_stream: SpectrumStreamService | None = spectrum_stream
            self.__m_shutdown_flag: threading.Event = threading.Event()
            self.__m_server: http.server.ThreadingHTTPServer | None = None
            self.__m_thread: threading.Thread | None = None
        except Exception:
            raise
        finally:
            pass

    def m_get_host(self) -> str:
        """Return server host IP."""
        try:
            return self.__m_host
        except Exception:
            return HttpServerConstants.DEFAULT_HOST
        finally:
            pass

    def m_get_port(self) -> int:
        """Return server listening port."""
        try:
            return self.__m_port
        except Exception:
            return HttpServerConstants.DEFAULT_PORT
        finally:
            pass

    def m_get_status(self) -> HttpServerStatus:
        """Return current server lifecycle status."""
        try:
            return self.__m_status
        except Exception:
            return HttpServerStatus.ERROR
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True if server is in RUNNING state."""
        try:
            return self.__m_status == HttpServerStatus.RUNNING
        except Exception:
            return False
        finally:
            pass

    def m_get_server_url(self) -> str:
        """Return complete HTTP base URL."""
        try:
            return f"http://{self.__m_host}:{self.__m_port}"
        except Exception:
            return ""
        finally:
            pass

    def m_get_static_service(self) -> StaticAssetService:
        """Return static asset service."""
        try:
            return self.__m_static_service
        except Exception:
            return self.__m_static_service
        finally:
            pass

    def __m_create_bound_handler_class(self) -> type[SimplyVoiceHttpRequestHandler]:
        """Create an isolated handler subclass bound to this server instance's dependencies."""
        try:
            bound_cls = type(
                "BoundSimplyVoiceHandler",
                (SimplyVoiceHttpRequestHandler,),
                {
                    "m_static_service": self.__m_static_service,
                    "m_api_router": self.__m_api_router,
                    "m_browser_audio_stream": self.__m_browser_audio_stream,
                    "m_recording_controller": self.__m_recording_controller,
                    "m_shutdown_flag": self.__m_shutdown_flag,
                    "m_telemetry_stream": self.__m_telemetry_stream,
                    "m_origin_guard": self.__m_origin_guard,
                    "m_vad_hook": self.__m_vad_hook,
                    "m_spectrum_stream": self.__m_spectrum_stream,
                    "timeout": self.__m_keep_alive_timeout_s,
                },
            )
            return cast(type[SimplyVoiceHttpRequestHandler], bound_cls)
        except Exception as exc:
            raise RuntimeError(f"Failed to bind HTTP request handler: {exc}") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Bind port, configure handler, and launch server on a background daemon thread."""
        try:
            if self.__m_status == HttpServerStatus.RUNNING:
                return ServiceResult.s_Ok(True, "Server is already running")

            self.__m_status = HttpServerStatus.STARTING
            self.__m_shutdown_flag.clear()

            handler_cls = self.__m_create_bound_handler_class()
            self.__m_server = http.server.ThreadingHTTPServer(
                (self.__m_host, self.__m_port),
                handler_cls,
            )
            self.__m_server.daemon_threads = True
            # Only opens the door; allowed before serving, so no early viewer gets a 503.
            if self.__m_spectrum_stream is not None:
                self.__m_spectrum_stream.m_start()

            self.__m_thread = threading.Thread(
                target=self.__m_server.serve_forever,
                name=HttpServerConstants.SERVER_THREAD_NAME,
                daemon=True,
            )
            self.__m_thread.start()
            if self.__m_telemetry_stream is not None:
                self.__m_telemetry_stream.m_start()
            if self.__m_vad_hook is not None:
                self.__m_vad_hook.m_start()

            self.__m_status = HttpServerStatus.RUNNING
            return ServiceResult.s_Ok(
                True,
                f"HTTP Server successfully started at {self.m_get_server_url()} "
                f"serving {self.__m_webapp_dir}",
            )
        except OSError as exc:
            if self.__m_spectrum_stream is not None:
                self.__m_spectrum_stream.m_stop()
            if self.__m_server is not None:
                self.__m_server.server_close()
                self.__m_server = None
            self.__m_status = HttpServerStatus.ERROR
            return ServiceResult.s_Err(
                f"Failed to start HTTP server on {self.__m_host}:{self.__m_port}: {exc}",
                code=StatusCode.ERROR,
                data=False,
            )
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Gracefully shut down server, abort active audio streams, and join daemon thread."""
        try:
            if self.__m_server is None or self.__m_status != HttpServerStatus.RUNNING:
                self.__m_status = HttpServerStatus.STOPPED
                return ServiceResult.s_Ok(True, "Server is not running")

            self.__m_status = HttpServerStatus.STOPPING
            if self.__m_vad_hook is not None:
                self.__m_vad_hook.m_stop()
            self.__m_shutdown_flag.set()
            if self.__m_telemetry_stream is not None:
                self.__m_telemetry_stream.m_stop()
            if self.__m_spectrum_stream is not None:
                self.__m_spectrum_stream.m_stop()

            self.__m_server.shutdown()
            self.__m_server.server_close()

            if self.__m_thread is not None and self.__m_thread.is_alive():
                self.__m_thread.join(timeout=HttpServerConstants.SHUTDOWN_TIMEOUT_SECONDS)

            self.__m_server = None
            self.__m_thread = None
            self.__m_status = HttpServerStatus.STOPPED
            return ServiceResult.s_Ok(True, "HTTP Server successfully stopped")
        except Exception as exc:
            self.__m_status = HttpServerStatus.ERROR
            return ServiceResult.s_Err(
                f"Error during HTTP server shutdown: {exc}",
                code=StatusCode.ERROR,
                data=False,
            )
        finally:
            pass
