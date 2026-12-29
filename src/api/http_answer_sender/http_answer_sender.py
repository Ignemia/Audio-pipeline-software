"""Sends the answers of one connection: headers, bytes, JSON and failed results."""

import http.server

from src.api.http_server_constants import HttpServerConstants
from src.api.mime_type_catalog import MimeTypeCatalog
from src.api.wire_json_encoder import WireJsonEncoder
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult


class HttpAnswerSender:
    """Writes complete answers to the client of one request handler."""

    def __init__(self, request: http.server.BaseHTTPRequestHandler) -> None:
        """Bind the request handler whose client gets the answers."""
        try:
            self.__m_request: http.server.BaseHTTPRequestHandler = request
        except Exception:
            raise
        finally:
            pass

    def m_send_headers(
        self, status_code: int, content_type: str, length: int, closes: bool = False
    ) -> bool:
        """Send status and the headers of every file and REST answer (no CORS header, KD-014)."""
        try:
            self.__m_request.send_response(status_code)
            self.__m_request.send_header(HttpServerConstants.HEADER_CONTENT_TYPE, content_type)
            self.__m_request.send_header(HttpServerConstants.HEADER_CONTENT_LENGTH, str(length))
            self.__m_request.send_header(
                HttpServerConstants.HEADER_CACHE_CONTROL, HttpServerConstants.CACHE_POLICY_NONE
            )
            if closes:
                self.__m_request.send_header(
                    HttpServerConstants.HEADER_CONNECTION, HttpServerConstants.CONNECTION_CLOSE
                )
            self.__m_request.end_headers()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_send_bytes(
        self, status_code: int, content_type: str, data: bytes, closes: bool = False
    ) -> bool:
        """Send a binary HTTP response with no-cache headers."""
        try:
            self.m_send_headers(status_code, content_type, len(data), closes)
            self.__m_request.wfile.write(data)
            return True
        except Exception:
            self.__m_request.close_connection = True
            return False
        finally:
            pass

    def m_send_json(
        self, status_code: int, payload: dict[str, object], closes: bool = False
    ) -> bool:
        """Send a JSON HTTP response; HTTP 500 when the payload cannot be written as JSON."""
        try:
            try:
                json_bytes = WireJsonEncoder.s_Encode(payload, indent=2).encode("utf-8")
            except Exception as exc:
                RuntimeLog.s_Error(
                    HttpServerConstants.MSG_ANSWER_NOT_JSON,
                    RuntimeEventCategory.API,
                    exc=exc,
                    path=self.__m_request.path,
                )
                status_code = HttpServerConstants.HTTP_INTERNAL_ERROR
                refusal = ServiceResult.s_Err(HttpServerConstants.MSG_ANSWER_NOT_JSON).m_to_dict()
                json_bytes = WireJsonEncoder.s_Encode(refusal, indent=2).encode("utf-8")
            return self.m_send_bytes(
                status_code=status_code,
                content_type=MimeTypeCatalog.MIME_MAP[".json"],
                data=json_bytes,
                closes=closes,
            )
        except Exception:
            self.__m_request.close_connection = True
            return False
        finally:
            pass

    def m_send_error(self, status_code: int, message: str, closes: bool = False) -> bool:
        """Send a failed result as JSON; closes ends the connection after it."""
        try:
            payload = ServiceResult.s_Err(message).m_to_dict()
            return self.m_send_json(status_code, payload, closes)
        except Exception:
            self.__m_request.close_connection = True
            return False
        finally:
            pass
