"""Answers a request for one of the live event streams."""

import http.server
import socket

from src.api.http_answer_sender import HttpAnswerSender
from src.api.http_handler_dependencies import HttpHandlerDependencies
from src.api.http_server_constants import HttpServerConstants
from src.api.i_sse_stream_service import ISseStreamService
from src.api.sse_client_channel import SsePopOutcome
from src.api.sse_packet_serializer import SsePacketSerializer
from src.api.sse_stream_constants import SseStreamConstants


class EventStreamResponder:
    """Sends the frames of one event stream until the client leaves or the server stops."""

    def __init__(
        self,
        request: http.server.BaseHTTPRequestHandler,
        dependencies: HttpHandlerDependencies,
    ) -> None:
        """Bind the request to answer and the services of its server."""
        try:
            self.__m_request: http.server.BaseHTTPRequestHandler = request
            self.__m_dependencies: HttpHandlerDependencies = dependencies
            self.__m_answers: HttpAnswerSender = HttpAnswerSender(request)
        except Exception:
            raise
        finally:
            pass

    def m_answer(self, stream: ISseStreamService) -> bool:
        """Stream Server-Sent-Events frames of one broadcaster until the client leaves."""
        channel = None
        try:
            open_res = stream.m_open_client()
            channel = open_res.m_get_data()
            if open_res.m_is_err() or channel is None:
                return self.__m_answers.m_send_error(
                    HttpServerConstants.HTTP_SERVICE_UNAVAILABLE,
                    open_res.m_get_message() or stream.m_get_capacity_message(),
                    closes=True,
                )
            self.__m_request.send_response(HttpServerConstants.HTTP_OK)
            for header_name, header_value in stream.m_get_stream_headers().items():
                self.__m_request.send_header(header_name, header_value)
            self.__m_request.end_headers()
            self.__m_request.close_connection = True
            self.__m_request.connection.settimeout(SseStreamConstants.SLOW_CLIENT_TIMEOUT_S)
            self.__m_request.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.__m_request.wfile.write(SsePacketSerializer.s_RetryPreamble(stream.m_get_retry_ms()))
            self.__m_request.wfile.flush()
            while not self.__m_dependencies.m_shutdown_flag.is_set():
                outcome, frame = channel.m_pop(stream.m_get_keepalive_s())
                if outcome == SsePopOutcome.CLOSED:
                    break
                if outcome == SsePopOutcome.TIMEOUT:
                    frame = SsePacketSerializer.s_Comment(SseStreamConstants.KEEPALIVE_COMMENT)
                self.__m_request.wfile.write(frame)
                self.__m_request.wfile.flush()
            return True
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            return True
        finally:
            if channel is not None:
                stream.m_close_client(channel)
