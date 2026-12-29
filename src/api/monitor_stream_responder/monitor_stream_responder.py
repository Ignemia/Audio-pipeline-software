"""Answers a request for the live monitor audio."""

import http.server
import time

from src.api.audio_stream_constants import AudioStreamConstants
from src.api.http_answer_sender import HttpAnswerSender
from src.api.http_handler_dependencies import HttpHandlerDependencies
from src.api.http_server_constants import HttpServerConstants
from src.api.socket_peer_probe import SocketPeerProbe


class MonitorStreamResponder:
    """Streams the monitor audio until the client leaves, a newer one comes or the server stops."""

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

    def m_answer(self) -> bool:
        """Stream live f32le PCM chunks over HTTP chunked transfer to browser Web Audio API."""
        try:
            stream_svc = self.__m_dependencies.m_browser_audio_stream
            if stream_svc is None:
                return self.__m_answers.m_send_error(
                    HttpServerConstants.HTTP_NOT_FOUND, HttpServerConstants.MSG_NO_MONITOR_STREAM
                )

            session_id = stream_svc.m_begin_session()
            self.__m_request.send_response(HttpServerConstants.HTTP_OK)
            self.__m_request.send_header(
                HttpServerConstants.HEADER_CONTENT_TYPE, AudioStreamConstants.CONTENT_TYPE_PCM
            )
            self.__m_request.send_header(
                HttpServerConstants.HEADER_TRANSFER_ENCODING, HttpServerConstants.TRANSFER_CHUNKED
            )
            self.__m_request.send_header(
                HttpServerConstants.HEADER_CACHE_CONTROL, HttpServerConstants.CACHE_POLICY_NONE
            )
            self.__m_request.send_header(
                HttpServerConstants.HEADER_CONNECTION, HttpServerConstants.CONNECTION_CLOSE
            )
            for header_name, header_value in stream_svc.m_get_stream_headers().items():
                self.__m_request.send_header(header_name, header_value)
            self.__m_request.end_headers()
            self.__m_request.close_connection = True

            next_check = time.monotonic() + AudioStreamConstants.CLIENT_CHECK_SECONDS
            while not self.__m_dependencies.m_shutdown_flag.is_set() and (
                stream_svc.m_is_session_current(session_id)
            ):
                if not stream_svc.m_drop_stale_and_check_chunk():
                    if time.monotonic() >= next_check:
                        if SocketPeerProbe.s_HasLeft(self.__m_request.connection):
                            break
                        next_check += AudioStreamConstants.CLIENT_CHECK_SECONDS
                    time.sleep(AudioStreamConstants.IDLE_POLL_SECONDS)
                    continue
                pcm_bytes = stream_svc.m_read_pcm_chunk(session_id=session_id)
                if not pcm_bytes:
                    break  # superseded by a newer monitor session
                chunk_hdr = f"{len(pcm_bytes):X}\r\n".encode("ascii")
                self.__m_request.wfile.write(chunk_hdr + pcm_bytes + b"\r\n")
                self.__m_request.wfile.flush()
            try:
                self.__m_request.wfile.write(AudioStreamConstants.CHUNK_TERMINATOR)
                self.__m_request.wfile.flush()
            except OSError:
                pass
            return True
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            return True
        finally:
            pass
