"""HTTP request handler for static files, REST endpoints, and live PCM streaming."""

import http.server
import io
import json
import socket
import time
from typing import Any, ClassVar

from src.api.api_route_constants import ApiRouteConstants
from src.api.audio_stream_constants import AudioStreamConstants
from src.api.deadline_socket_reader import DeadlineSocketReader
from src.api.enums import HttpMethod
from src.api.http_handler_dependencies import HttpHandlerDependencies
from src.api.http_server_constants import HttpServerConstants
from src.api.i_sse_stream_service import ISseStreamService
from src.api.mime_type_catalog import MimeTypeCatalog
from src.api.sse_packet_serializer import SsePacketSerializer
from src.api.telemetry_stream_constants import TelemetryStreamConstants
from src.diagnostics import ApiActionLogger, RuntimeEventCategory
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode


class SimplyVoiceHttpRequestHandler(http.server.BaseHTTPRequestHandler):
    """HTTP request handler routing requests to static files, REST endpoints, and live PCM stream.
    """

    protocol_version = "HTTP/1.1"
    timeout: ClassVar[float | None] = None  # each server sets its own on the socket
    m_dependencies: HttpHandlerDependencies

    __m_reader: DeadlineSocketReader | None = None

    def __init__(
        self,
        dependencies: HttpHandlerDependencies,
        request: socket.socket,
        *address_and_server: Any,
    ) -> None:
        """Bind the server's services, then serve the connection if a slot is free."""
        try:
            self.m_dependencies = dependencies
            # Without a slot nothing is read, and the server closes the connection.
            if dependencies.m_connection_slots.acquire(blocking=False):
                try:
                    request.settimeout(dependencies.m_timeout_s)
                    super().__init__(request, *address_and_server)
                finally:
                    dependencies.m_connection_slots.release()
        except Exception:
            raise
        finally:
            pass

    def setup(self) -> Any:
        """Read through a reader that also limits the time of a whole request."""
        try:
            super().setup()
            self.rfile.close()
            self.__m_reader = self.m_dependencies.m_new_input_reader(self.connection)
            self.rfile = io.BufferedReader(self.__m_reader)
            return True
        except Exception:
            raise
        finally:
            pass

    def handle_one_request(self) -> Any:
        """Handle one HTTP/1.1 request, closing cleanly on client disconnect or timeout."""
        try:
            if self.__m_reader is not None:  # set up for a connection
                self.__m_reader.m_begin_request()
            super().handle_one_request()
            return True
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError, TimeoutError):
            self.close_connection = True
            return False
        finally:
            pass

    def __m_read_request_body(self) -> bytes:
        """Read bounded request body bytes based on Content-Length header."""
        try:
            raw_len = self.headers.get(HttpServerConstants.HEADER_CONTENT_LENGTH, "0")
            try:
                content_length = max(0, int(raw_len))
            except ValueError:
                content_length = 0
            if content_length == 0:
                return b""
            capped = min(content_length, ApiRouteConstants.MAX_BODY_BYTES + 1)
            return self.rfile.read(capped)
        except TimeoutError:
            self.close_connection = True  # the rest of the body is not a next request
            return b""
        except Exception:
            return b""
        finally:
            pass

    def __m_handle_api_dispatch(self, method: HttpMethod) -> bool:
        """Dispatch /api/* request through ApiRouter and emit JSON response."""
        category = RuntimeEventCategory.API
        try:
            if self.m_dependencies.m_api_router is None:
                return self.m_send_json_response(
                    HttpServerConstants.HTTP_NOT_FOUND,
                    ServiceResult.s_Err(
                        "API router not initialized", StatusCode.ERROR
                    ).m_to_dict(),
                )
            if not self.__m_is_origin_allowed():  # every API route, KD-014
                return self.__m_send_stream_error(
                    TelemetryStreamConstants.HTTP_FORBIDDEN, TelemetryStreamConstants.MSG_FORBIDDEN
                )
            route = self.m_dependencies.m_api_router.m_find_route(method, self.path)
            if route is not None:
                category = route.m_get_category()
            started = time.perf_counter()
            body = self.__m_read_request_body()
            status_code, payload = self.m_dependencies.m_api_router.m_dispatch(
                method, self.path, body
            )
            ApiActionLogger.s_LogDispatch(
                method.name,
                self.path,
                status_code,
                (time.perf_counter() - started) * DspBaseConstants.MS_PER_SEC,
                body,
                payload,
                category,
                route is not None and route.m_is_polled(),
            )
            return self.m_send_json_response(status_code=status_code, payload=payload)
        except Exception as exc:
            ApiActionLogger.s_LogFailure(method.name, self.path, exc, category)
            return self.m_send_json_response(
                HttpServerConstants.HTTP_INTERNAL_ERROR,
                ServiceResult.s_Err(f"API dispatch failed: {exc}", StatusCode.ERROR).m_to_dict(),
            )
        finally:
            pass

    def __m_stream_browser_monitor_pcm(self) -> bool:
        """Stream live f32le PCM chunks over HTTP chunked transfer to browser Web Audio API."""
        stream_svc = self.m_dependencies.m_browser_audio_stream
        if not self.__m_is_origin_allowed():
            return self.__m_send_stream_error(
                TelemetryStreamConstants.HTTP_FORBIDDEN, TelemetryStreamConstants.MSG_FORBIDDEN
            )
        if stream_svc is None:
            try:
                return self.m_send_json_response(
                    HttpServerConstants.HTTP_NOT_FOUND,
                    ServiceResult.s_Err("Browser monitor audio stream unavailable").m_to_dict(),
                )
            except Exception:
                return False
            finally:
                pass

        session_id = stream_svc.m_begin_session()
        try:
            self.send_response(HttpServerConstants.HTTP_OK)
            self.send_header("Content-Type", AudioStreamConstants.CONTENT_TYPE_PCM)
            self.send_header("Transfer-Encoding", "chunked")
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Connection", "close")
            for header_name, header_value in stream_svc.m_get_stream_headers().items():
                self.send_header(header_name, header_value)
            self.end_headers()
            self.close_connection = True

            while not self.m_dependencies.m_shutdown_flag.is_set() and (
                stream_svc.m_is_session_current(session_id)
            ):
                if not stream_svc.m_drop_stale_and_check_chunk():
                    time.sleep(AudioStreamConstants.IDLE_POLL_SECONDS)
                    continue
                pcm_bytes = stream_svc.m_read_pcm_chunk(session_id=session_id)
                if not pcm_bytes:
                    break  # superseded by a newer monitor session
                chunk_hdr = f"{len(pcm_bytes):X}\r\n".encode("ascii")
                self.wfile.write(chunk_hdr + pcm_bytes + b"\r\n")
                self.wfile.flush()
            try:
                self.wfile.write(AudioStreamConstants.CHUNK_TERMINATOR)
                self.wfile.flush()
            except OSError:
                pass
            return True
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            return True
        finally:
            pass

    def __m_is_origin_allowed(self) -> bool:
        """Return True when no guard is bound or the Host/Origin headers pass the allow-list."""
        try:
            if self.m_dependencies.m_origin_guard is None:
                return True
            return self.m_dependencies.m_origin_guard.m_is_allowed(
                self.headers.get("Host"), self.headers.get("Origin")
            )
        except Exception:
            return False
        finally:
            pass

    def __m_send_stream_error(self, status_code: int, message: str) -> bool:
        """Send a small JSON error for a streaming route without any CORS header."""
        try:
            body = json.dumps(ServiceResult.s_Err(message).m_to_dict()).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True
            return True
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    def __m_stream_sse(self, stream: ISseStreamService) -> bool:
        """Stream Server-Sent-Events frames of one broadcaster until the client leaves."""
        try:
            if not self.__m_is_origin_allowed():
                return self.__m_send_stream_error(
                    TelemetryStreamConstants.HTTP_FORBIDDEN, TelemetryStreamConstants.MSG_FORBIDDEN
                )
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass
        channel = None
        try:
            open_res = stream.m_open_client()
            channel = open_res.m_get_data()
            if open_res.m_is_err() or channel is None:
                return self.__m_send_stream_error(
                    TelemetryStreamConstants.HTTP_SERVICE_UNAVAILABLE,
                    open_res.m_get_message() or stream.m_get_capacity_message(),
                )
            self.send_response(TelemetryStreamConstants.HTTP_OK)
            for header_name, header_value in stream.m_get_stream_headers().items():
                self.send_header(header_name, header_value)
            self.end_headers()
            self.close_connection = True
            self.connection.settimeout(TelemetryStreamConstants.SLOW_CLIENT_TIMEOUT_S)
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.wfile.write(SsePacketSerializer.s_RetryPreamble(stream.m_get_retry_ms()))
            self.wfile.flush()
            while not self.m_dependencies.m_shutdown_flag.is_set():
                res = channel.m_pop(stream.m_get_keepalive_s())
                frame = res.m_get_data()
                if res.m_is_ok() and frame is not None:
                    self.wfile.write(frame)
                elif res.m_get_code() == StatusCode.WARNING:
                    self.wfile.write(
                        SsePacketSerializer.s_Comment(TelemetryStreamConstants.KEEPALIVE_COMMENT)
                    )
                else:
                    break
                self.wfile.flush()
            return True
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            return True
        finally:
            if channel is not None:
                stream.m_close_client(channel)

    def __m_serve_recording_wav(self, clean_path: str) -> bool:
        """Serve GET /api/recordings/<rec_id>/audio/<track> as audio/wav."""
        try:
            if not self.__m_is_origin_allowed():
                return self.__m_send_stream_error(
                    TelemetryStreamConstants.HTTP_FORBIDDEN, TelemetryStreamConstants.MSG_FORBIDDEN
                )
            if self.m_dependencies.m_recording_controller is None:
                return self.m_send_json_response(
                    HttpServerConstants.HTTP_NOT_FOUND,
                    ServiceResult.s_Err("Recording service unavailable").m_to_dict(),
                )
            prefix = ApiRouteConstants.ROUTE_RECORDING_AUDIO_PREFIX
            segment = ApiRouteConstants.ROUTE_RECORDING_AUDIO_SEGMENT
            remainder = clean_path[len(prefix) :]
            parts = remainder.split(segment)
            if len(parts) != 2:
                return self.m_send_json_response(
                    HttpServerConstants.HTTP_NOT_FOUND,
                    ServiceResult.s_Err("Invalid recording audio path").m_to_dict(),
                )

            rec_id, track_name = parts[0], parts[1]
            res = self.m_dependencies.m_recording_controller.m_resolve_audio_file(
                rec_id=rec_id, track_name=track_name
            )
            wav_path = res.m_get_data()
            if res.m_is_err() or wav_path is None:
                return self.m_send_json_response(
                    HttpServerConstants.HTTP_NOT_FOUND,
                    res.m_to_dict(),
                )
            try:
                wav_bytes = wav_path.read_bytes()
            except OSError:
                return self.m_send_json_response(
                    HttpServerConstants.HTTP_INTERNAL_ERROR,
                    ServiceResult.s_Err("Failed to read WAV recording").m_to_dict(),
                )
            return self.m_send_bytes_response(
                status_code=HttpServerConstants.HTTP_OK,
                content_type=MimeTypeCatalog.MIME_MAP[".wav"],
                data=wav_bytes,
            )
        except Exception as exc:
            return self.m_send_json_response(
                HttpServerConstants.HTTP_INTERNAL_ERROR,
                ServiceResult.s_Err(f"Recording audio error: {exc}").m_to_dict(),
            )
        finally:
            pass

    def do_GET(self) -> bool:
        """Handle HTTP GET requests across PCM audio stream, WAV recordings, API, and GUI."""
        try:
            clean_path = self.path.split("?")[0].split("#")[0].rstrip("/") or "/"

            for stream in self.m_dependencies.m_streams:
                if clean_path == stream.m_get_route():
                    return self.__m_stream_sse(stream)

            if clean_path == AudioStreamConstants.ROUTE_MONITOR_STREAM:
                return self.__m_stream_browser_monitor_pcm()

            if (
                clean_path.startswith(ApiRouteConstants.ROUTE_RECORDING_AUDIO_PREFIX)
                and ApiRouteConstants.ROUTE_RECORDING_AUDIO_SEGMENT in clean_path
            ):
                return self.__m_serve_recording_wav(clean_path)

            if clean_path.startswith(ApiRouteConstants.API_PREFIX):
                return self.__m_handle_api_dispatch(HttpMethod.GET)

            if self.m_dependencies.m_static_service is None:
                self.send_error(
                    HttpServerConstants.HTTP_INTERNAL_ERROR, "Static service uninitialized"
                )
                return False

            asset_path = self.m_dependencies.m_static_service.m_resolve_asset_path(self.path)
            if asset_path is None:
                self.send_error(
                    HttpServerConstants.HTTP_NOT_FOUND, f"Resource not found: {self.path}"
                )
                return False

            content_bytes = self.m_dependencies.m_static_service.m_read_asset_bytes(asset_path)
            if content_bytes is None:
                self.send_error(
                    HttpServerConstants.HTTP_INTERNAL_ERROR, "Failed to read file"
                )
                return False

            mime_type = self.m_dependencies.m_static_service.m_get_mime_type(asset_path)
            return self.m_send_bytes_response(
                status_code=HttpServerConstants.HTTP_OK,
                content_type=mime_type,
                data=content_bytes,
            )
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    def do_POST(self) -> bool:
        """Handle HTTP POST REST requests."""
        try:
            return self.__m_handle_api_dispatch(HttpMethod.POST)
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    def do_PUT(self) -> bool:
        """Handle HTTP PUT REST requests."""
        try:
            return self.__m_handle_api_dispatch(HttpMethod.PUT)
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    def do_DELETE(self) -> bool:
        """Handle HTTP DELETE REST requests."""
        try:
            return self.__m_handle_api_dispatch(HttpMethod.DELETE)
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    def do_HEAD(self) -> bool:
        """Handle HTTP HEAD requests."""
        try:
            if self.m_dependencies.m_static_service is None:
                self.send_error(
                    HttpServerConstants.HTTP_INTERNAL_ERROR, "Static service uninitialized"
                )
                return False

            asset_path = self.m_dependencies.m_static_service.m_resolve_asset_path(self.path)
            if asset_path is None:
                self.send_error(
                    HttpServerConstants.HTTP_NOT_FOUND, f"Resource not found: {self.path}"
                )
                return False

            mime_type = self.m_dependencies.m_static_service.m_get_mime_type(asset_path)
            self.send_response(HttpServerConstants.HTTP_OK)
            self.send_header("Content-Type", mime_type)
            self.send_header("Content-Length", str(asset_path.stat().st_size))
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.end_headers()
            return True
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    def do_OPTIONS(self) -> bool:
        """Answer OPTIONS without any CORS header: only same-origin pages may call the API."""
        try:
            self.send_response(HttpServerConstants.HTTP_OK)
            self.send_header("Content-Length", "0")
            self.send_header("Allow", "GET, POST, PUT, DELETE, OPTIONS")
            self.end_headers()
            return True
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    def m_send_bytes_response(
        self, status_code: int, content_type: str, data: bytes
    ) -> bool:
        """Send a binary HTTP response with no-cache headers (and no CORS header, KD-014)."""
        try:
            self.send_response(status_code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.end_headers()
            self.wfile.write(data)
            return True
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    def m_send_json_response(
        self, status_code: int, payload: dict[str, object]
    ) -> bool:
        """Send a JSON HTTP response."""
        try:
            json_bytes = json.dumps(payload, indent=2).encode("utf-8")
            return self.m_send_bytes_response(
                status_code=status_code,
                content_type=MimeTypeCatalog.MIME_MAP[".json"],
                data=json_bytes,
            )
        except Exception:
            return False
        finally:
            pass

    def log_message(self, format: str, *args: Any) -> Any:  # noqa: A002
        """Custom logger suppressing verbose stdout socket logging."""
        try:
            _ = (format, args)
            return True
        except Exception:
            return False
        finally:
            pass
