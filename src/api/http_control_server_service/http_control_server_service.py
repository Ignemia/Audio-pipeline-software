"""Embedded HTTP server lifecycle manager, socket binding, and daemon thread."""

import errno
import http.server
import socket
import sys
import threading
from functools import partial
from pathlib import Path

from src.api.api_router import ApiRouter
from src.api.enums import HttpServerStatus
from src.api.host_origin_guard import HostOriginGuard
from src.api.http_handler_dependencies import HttpHandlerDependencies
from src.api.http_server_constants import HttpServerConstants
from src.api.i_recording_file_resolver import IRecordingFileResolver
from src.api.i_sse_stream_service import ISseStreamService
from src.api.simply_voice_http_request_handler import SimplyVoiceHttpRequestHandler
from src.api.static_asset_service import StaticAssetService
from src.audio import BrowserAudioStreamService
from src.common import RepositoryRoot, WorkerThread
from src.diagnostics import RuntimeEventCategory, RuntimeLog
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
        origin_guard: HostOriginGuard | None = None,
        streams: tuple[ISseStreamService, ...] = (),
    ) -> None:
        """Configure bind address, static root, router, PCM and event streams, and guard."""
        try:
            self.__m_host: str = host
            self.__m_requested_port: int = port  # 0: the system picks a free one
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
            self.__m_origin_guard: HostOriginGuard | None = origin_guard
            self.__m_streams: tuple[ISseStreamService, ...] = tuple(streams)
            self.__m_shutdown_flag: threading.Event = threading.Event()
            self.__m_dependencies: HttpHandlerDependencies | None = None
            self.__m_server: http.server.ThreadingHTTPServer | None = None
            self.__m_thread: WorkerThread | None = None
        except Exception:
            raise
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

    def m_get_port(self) -> int:
        """Return the port the server listens on; before the first start, the requested one."""
        try:
            return self.__m_port
        except Exception:
            return 0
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

    def __m_bind_dependencies(self) -> HttpHandlerDependencies:
        """Return what the request handlers of this server work with."""
        try:
            return HttpHandlerDependencies(
                m_static_service=self.__m_static_service,
                m_shutdown_flag=self.__m_shutdown_flag,
                m_timeout_s=self.__m_keep_alive_timeout_s,
                m_api_router=self.__m_api_router,
                m_browser_audio_stream=self.__m_browser_audio_stream,
                m_recording_controller=self.__m_recording_controller,
                m_origin_guard=self.__m_origin_guard,
                m_streams=self.__m_streams,
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to bind HTTP request handler: {exc}") from exc
        finally:
            pass

    def __m_start_streams(self) -> tuple[str, ...]:
        """Start every stream; return a text for each that did not start (the page works on)."""
        try:
            missing = tuple(
                HttpServerConstants.MSG_STREAM_NOT_STARTED.format(route=stream.m_get_route())
                for stream in self.__m_streams
                if not stream.m_start()
            )
            for text in missing:
                RuntimeLog.s_Error(text, RuntimeEventCategory.API)
            return missing
        except Exception:
            raise
        finally:
            pass

    def __m_stop_streams(self) -> bool:
        """Stop every stream; one that hangs is logged and does not keep the others alive."""
        try:
            hanging = [
                stream.m_get_route() for stream in self.__m_streams if not stream.m_stop()
            ]
            if hanging:
                RuntimeLog.s_Warning(
                    HttpServerConstants.MSG_STREAM_NOT_STOPPED,
                    RuntimeEventCategory.API,
                    routes=", ".join(hanging),
                )
            return not hanging
        except Exception:
            raise
        finally:
            pass

    def __m_open_port(
        self, dependencies: HttpHandlerDependencies
    ) -> http.server.ThreadingHTTPServer:
        """Return a server that listens on the port as its only owner; raises when it is taken.

        On Windows the address reuse of the standard library lets a second program share the port.
        Elsewhere it only frees the port of a server that has just ended.
        """
        server: http.server.ThreadingHTTPServer | None = None
        try:
            server = http.server.ThreadingHTTPServer(
                (self.__m_host, self.__m_requested_port),
                partial(SimplyVoiceHttpRequestHandler, dependencies),
                bind_and_activate=False,
            )
            if sys.platform == "win32":
                server.allow_reuse_address = False
                server.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            server.server_bind()
            server.server_activate()
            return server
        except Exception:
            if server is not None:
                server.server_close()
            raise
        finally:
            pass

    def __m_describe_failure(self, exc: Exception) -> str:
        """Return why the server did not start; a taken port gets the way out as well."""
        try:
            if isinstance(exc, OSError) and exc.errno == errno.EADDRINUSE:
                return HttpServerConstants.MSG_PORT_IN_USE.format(
                    port=self.__m_requested_port, url=self.m_get_server_url()
                )
            return f"Failed to start HTTP server on {self.__m_host}:{self.__m_port}: {exc}"
        except Exception:
            raise
        finally:
            pass

    def m_bind(self) -> ServiceResult[bool]:
        """Take the port without answering yet; callers wait until m_start.

        A second app fails here, before it opens a sound device or touches a file.
        """
        try:
            if self.__m_server is not None:
                return ServiceResult.s_Ok(True)
            self.__m_status = HttpServerStatus.STARTING
            self.__m_shutdown_flag.clear()
            self.__m_dependencies = self.__m_bind_dependencies()
            self.__m_server = self.__m_open_port(self.__m_dependencies)
            self.__m_port = self.__m_server.server_address[1]
            self.__m_server.daemon_threads = True
            return ServiceResult.s_Ok(True)
        except Exception as exc:  # also OverflowError for a port outside the range
            self.__m_status = HttpServerStatus.ERROR
            return ServiceResult.s_Err(
                self.__m_describe_failure(exc), code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Take the port unless m_bind has, then answer requests on a background daemon thread."""
        try:
            if self.__m_status == HttpServerStatus.RUNNING:
                return ServiceResult.s_Ok(True, HttpServerConstants.MSG_ALREADY_RUNNING)

            bound = self.m_bind()
            if self.__m_server is None:
                return bound
            # Before serving, so no early viewer is refused.
            missing = self.__m_start_streams()

            self.__m_thread = WorkerThread(
                HttpServerConstants.SERVER_THREAD_NAME, self.__m_server.serve_forever
            )
            started = self.__m_thread.m_start()
            if started.m_is_err():
                raise RuntimeError(started.m_get_message())

            self.__m_status = HttpServerStatus.RUNNING
            started_text = HttpServerConstants.MSG_STARTED.format(
                url=self.m_get_server_url(), directory=self.__m_webapp_dir
            )
            return ServiceResult.s_Ok(True, ". ".join((started_text, *missing)))
        except Exception as exc:
            self.__m_stop_streams()
            if self.__m_server is not None:
                if self.__m_thread is not None and self.__m_thread.m_is_running():
                    self.__m_server.shutdown()
                self.__m_server.server_close()
                self.__m_server = None
            self.__m_status = HttpServerStatus.ERROR
            return ServiceResult.s_Err(
                self.__m_describe_failure(exc), code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Finish the requests in progress, refuse new ones, end the streams and the server.

        No request reaches a controller after this returns, unless one took too long.
        """
        try:
            if self.__m_server is None or self.__m_status != HttpServerStatus.RUNNING:
                if self.__m_server is not None and self.__m_status == HttpServerStatus.STARTING:
                    self.__m_server.server_close()  # the port was taken, but nothing served
                    self.__m_server = None
                self.__m_status = HttpServerStatus.STOPPED
                return ServiceResult.s_Ok(True, HttpServerConstants.MSG_NOT_RUNNING)

            self.__m_status = HttpServerStatus.STOPPING
            if self.__m_dependencies is not None and not (
                self.__m_dependencies.m_request_gate.m_close(
                    HttpServerConstants.REQUEST_DRAIN_TIMEOUT_SECONDS
                )
            ):
                RuntimeLog.s_Warning(
                    HttpServerConstants.MSG_REQUEST_STILL_RUNS, RuntimeEventCategory.API
                )
            # Before the shutdown flag: the speech hook still has to send its release edge.
            self.__m_stop_streams()
            self.__m_shutdown_flag.set()

            self.__m_server.shutdown()
            self.__m_server.server_close()

            if self.__m_thread is not None:
                ended = self.__m_thread.m_stop(HttpServerConstants.SHUTDOWN_TIMEOUT_SECONDS)
                if ended.m_is_err():
                    RuntimeLog.s_Warning(
                        HttpServerConstants.MSG_THREAD_NOT_STOPPED,
                        RuntimeEventCategory.API,
                        reason=ended.m_get_message(),
                    )

            self.__m_server = None
            self.__m_thread = None
            self.__m_status = HttpServerStatus.STOPPED
            return ServiceResult.s_Ok(True, HttpServerConstants.MSG_STOPPED)
        except Exception as exc:
            self.__m_status = HttpServerStatus.ERROR
            return ServiceResult.s_Err(
                f"Error during HTTP server shutdown: {exc}",
                code=StatusCode.ERROR,
                data=False,
            )
        finally:
            pass
