"""HTTP request handler that chooses who answers: a file, a REST route or a stream."""

import http.server
import io
import socket
import time
from typing import Any, ClassVar

from src.api.api_route_constants import ApiRouteConstants
from src.api.audio_stream_constants import AudioStreamConstants
from src.api.deadline_socket_reader import DeadlineSocketReader
from src.api.enums import HttpMethod
from src.api.event_stream_responder import EventStreamResponder
from src.api.http_answer_sender import HttpAnswerSender
from src.api.http_handler_dependencies import HttpHandlerDependencies
from src.api.http_server_constants import HttpServerConstants
from src.api.monitor_stream_responder import MonitorStreamResponder
from src.api.recording_audio_responder import RecordingAudioResponder
from src.api.request_body_reader import RequestBodyReader
from src.common import UrlPath
from src.diagnostics import ApiActionLogger, RuntimeEventCategory, RuntimeLog
from src.dsp_core import TimeUnitConstants


class SimplyVoiceHttpRequestHandler(http.server.BaseHTTPRequestHandler):
    """Checks the origin of a request and hands it to a GUI file, a REST route or a responder."""

    protocol_version = "HTTP/1.1"
    timeout: ClassVar[float | None] = None  # each server sets its own on the socket
    m_dependencies: HttpHandlerDependencies

    __m_reader: DeadlineSocketReader | None = None
    __m_answers: HttpAnswerSender
    __m_body: RequestBodyReader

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
            elif not dependencies.m_refusal_logged.is_set():
                dependencies.m_refusal_logged.set()  # once: a flood must not fill the log
                RuntimeLog.s_Error(
                    HttpServerConstants.MSG_CONNECTIONS_FULL, RuntimeEventCategory.API
                )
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
            self.__m_answers = HttpAnswerSender(self)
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
            self.headers = self.MessageClass()  # not those of the request before
            self.__m_body = RequestBodyReader(self)
            super().handle_one_request()
            return True
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError, TimeoutError):
            self.close_connection = True
            return False
        finally:
            pass

    def send_response(self, code: int, message: str | None = None) -> Any:
        """Begin any answer: no other page may show it in a frame or guess its type.

        One that cannot take the whole request body is the last one of its connection.
        """
        try:
            is_body_taken = self.__m_body.m_discard()
            super().send_response(code, message)
            for header_name, header_value in HttpServerConstants.SAFETY_HEADERS:
                self.send_header(header_name, header_value)
            if not is_body_taken:
                self.send_header(
                    HttpServerConstants.HEADER_CONNECTION, HttpServerConstants.CONNECTION_CLOSE
                )
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_handle_api_dispatch(self, method: HttpMethod) -> bool:
        """Dispatch /api/* request through ApiRouter and emit JSON response."""
        category = RuntimeEventCategory.API
        entered = False
        try:
            if self.m_dependencies.m_api_router is None:
                return self.__m_answers.m_send_error(
                    HttpServerConstants.HTTP_NOT_FOUND, HttpServerConstants.MSG_NO_API_ROUTER
                )
            route = self.m_dependencies.m_api_router.m_find_route(method, self.path)
            if route is not None:
                category = route.m_get_category()
            started = time.perf_counter()
            body_status, body = self.__m_body.m_read()
            entered = self.m_dependencies.m_request_gate.m_enter()
            if not entered:
                return self.__m_answers.m_send_error(
                    HttpServerConstants.HTTP_SERVICE_UNAVAILABLE,
                    HttpServerConstants.MSG_STOPPING,
                    closes=True,
                )
            if body_status != HttpServerConstants.HTTP_OK:
                return self.__m_answers.m_send_error(
                    body_status, HttpServerConstants.BODY_PROBLEMS[body_status]
                )
            status_code, payload = self.m_dependencies.m_api_router.m_dispatch(
                method, self.path, body
            )
            ApiActionLogger.s_LogDispatch(
                method.name,
                self.path,
                status_code,
                (time.perf_counter() - started) * TimeUnitConstants.MS_PER_SEC,
                body,
                payload,
                category,
                route is not None and route.m_is_polled(),
            )
            return self.__m_answers.m_send_json(status_code=status_code, payload=payload)
        except Exception as exc:
            ApiActionLogger.s_LogFailure(method.name, self.path, exc, category)
            return self.__m_answers.m_send_error(
                HttpServerConstants.HTTP_INTERNAL_ERROR, HttpServerConstants.MSG_REQUEST_FAILED
            )
        finally:
            if entered:
                self.m_dependencies.m_request_gate.m_leave()

    def __m_is_origin_allowed(self) -> bool:
        """Return True when no guard is bound or it lets the headers of the request pass."""
        try:
            if self.m_dependencies.m_origin_guard is None:
                return True
            return self.m_dependencies.m_origin_guard.m_is_allowed(
                self.headers.get(HttpServerConstants.HEADER_HOST),
                self.headers.get(HttpServerConstants.HEADER_ORIGIN),
                self.headers.get(HttpServerConstants.HEADER_FETCH_SITE),
            )
        except Exception:
            return False
        finally:
            pass

    def __m_handle_api(self) -> bool:
        """The one gate of every API route (KD-014), then the stream, WAV file or REST answer."""
        try:
            if not self.__m_is_origin_allowed():
                return self.__m_answers.m_send_error(
                    HttpServerConstants.HTTP_FORBIDDEN,
                    HttpServerConstants.MSG_FORBIDDEN,
                    closes=True,
                )
            method = HttpMethod(self.command)
            if method != HttpMethod.GET:
                return self.__m_handle_api_dispatch(method)
            clean_path = UrlPath.s_Clean(self.path)
            for stream in self.m_dependencies.m_streams:
                if clean_path == stream.m_get_route():
                    return EventStreamResponder(self, self.m_dependencies).m_answer(stream)
            if clean_path == AudioStreamConstants.ROUTE_MONITOR_STREAM:
                return MonitorStreamResponder(self, self.m_dependencies).m_answer()
            if (
                clean_path.startswith(ApiRouteConstants.ROUTE_RECORDING_AUDIO_PREFIX)
                and ApiRouteConstants.ROUTE_RECORDING_AUDIO_SEGMENT in clean_path
            ):
                return RecordingAudioResponder(self, self.m_dependencies).m_answer(clean_path)
            return self.__m_handle_api_dispatch(method)
        except (ConnectionError, TimeoutError):  # the client left
            self.close_connection = True
            return False
        except Exception as exc:
            ApiActionLogger.s_LogFailure(self.command, self.path, exc)
            self.close_connection = True
            return False
        finally:
            pass

    def __m_serve_static(self, sends_body: bool) -> bool:
        """Answer GET and HEAD of a GUI file; HEAD gets the headers without the content."""
        try:
            static_service = self.m_dependencies.m_static_service
            if static_service is None:
                self.send_error(
                    HttpServerConstants.HTTP_INTERNAL_ERROR,
                    HttpServerConstants.MSG_NO_STATIC_SERVICE,
                )
                return False

            asset_path = static_service.m_resolve_asset_path(self.path)
            if asset_path is None:
                self.send_error(
                    HttpServerConstants.HTTP_NOT_FOUND,
                    HttpServerConstants.MSG_RESOURCE_NOT_FOUND.format(path=self.path),
                )
                return False

            mime_type = static_service.m_get_mime_type(asset_path)
            if not sends_body:
                return self.__m_answers.m_send_headers(
                    HttpServerConstants.HTTP_OK, mime_type, asset_path.stat().st_size
                )
            content_bytes = static_service.m_read_asset_bytes(asset_path)
            if content_bytes is None:
                self.send_error(
                    HttpServerConstants.HTTP_INTERNAL_ERROR, HttpServerConstants.MSG_FILE_UNREADABLE
                )
                return False
            return self.__m_answers.m_send_bytes(
                status_code=HttpServerConstants.HTTP_OK,
                content_type=mime_type,
                data=content_bytes,
            )
        except (ConnectionError, TimeoutError):  # the client left
            self.close_connection = True
            return False
        except Exception as exc:
            ApiActionLogger.s_LogFailure(self.command, self.path, exc)
            self.close_connection = True
            return False
        finally:
            pass

    def do_GET(self) -> bool:
        """Handle HTTP GET requests: an API route, else a GUI file."""
        try:
            clean_path = UrlPath.s_Clean(self.path)
            if clean_path.startswith(ApiRouteConstants.API_PREFIX):
                return self.__m_handle_api()
            return self.__m_serve_static(sends_body=True)
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    def do_POST(self) -> bool:
        """Handle the writing REST requests (POST, PUT, DELETE; self.command names the verb)."""
        try:
            return self.__m_handle_api()
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    do_PUT = do_POST
    do_DELETE = do_POST

    def do_HEAD(self) -> bool:
        """Handle HTTP HEAD requests."""
        try:
            return self.__m_serve_static(sends_body=False)
        except Exception:
            self.close_connection = True
            return False
        finally:
            pass

    def do_OPTIONS(self) -> bool:
        """Answer OPTIONS without any CORS header: only same-origin pages may call the API."""
        try:
            self.send_response(HttpServerConstants.HTTP_OK)
            self.send_header(HttpServerConstants.HEADER_CONTENT_LENGTH, "0")
            verbs = ", ".join(verb.value for verb in HttpMethod)
            self.send_header(HttpServerConstants.HEADER_ALLOW, verbs)
            self.end_headers()
            return True
        except Exception:
            self.close_connection = True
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
