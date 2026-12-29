"""Takes the body of one HTTP request from the connection."""

import http.server

from src.api.api_route_constants import ApiRouteConstants
from src.api.http_server_constants import HttpServerConstants


class RequestBodyReader:
    """Reads the body of a request, or throws it away when the request is refused.

    A client may still be sending when its request is refused. Closing the connection with
    unread bytes in it resets it, and the client would never see the answer.
    """

    def __init__(self, request: http.server.BaseHTTPRequestHandler) -> None:
        """Bind the request handler whose current request is meant."""
        try:
            self.__m_request: http.server.BaseHTTPRequestHandler = request
        except Exception:
            raise
        finally:
            pass

    def __m_get_length(self) -> int:
        """Return the announced length of the body; 0 without a valid one."""
        try:
            raw = self.__m_request.headers.get(HttpServerConstants.HEADER_CONTENT_LENGTH, "0")
            return max(0, int(raw))
        except ValueError:
            return 0
        finally:
            pass

    def m_read(self) -> bytes:
        """Return the body, cut one byte over the limit so that the router can refuse it."""
        try:
            length = self.__m_get_length()
            if length == 0:
                return b""
            return self.__m_request.rfile.read(min(length, ApiRouteConstants.MAX_BODY_BYTES + 1))
        except TimeoutError:
            self.__m_request.close_connection = True  # the rest is not a next request
            return b""
        except Exception:
            return b""
        finally:
            pass

    def m_discard(self) -> bool:
        """Read and forget the body, up to a limit; False when a part of it is left."""
        try:
            left = self.__m_get_length()
            budget = HttpServerConstants.MAX_DISCARDED_BODY_BYTES
            while left > 0 and budget > 0:
                piece = self.__m_request.rfile.read(
                    min(left, budget, HttpServerConstants.DISCARD_PIECE_BYTES)
                )
                if not piece:
                    return False
                left -= len(piece)
                budget -= len(piece)
            return left == 0
        except OSError:  # also the time limit of the request
            return False
        finally:
            pass
