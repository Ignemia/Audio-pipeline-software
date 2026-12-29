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
        """Bind the request handler; every request needs a new reader."""
        try:
            self.__m_request: http.server.BaseHTTPRequestHandler = request
            self.__m_left: int | None = None  # bytes still to come; None: not looked at yet
            self.__m_is_lost: bool = False  # the end of the body cannot be found any more
        except Exception:
            raise
        finally:
            pass

    def __m_look_at_headers(self) -> int:
        """Return how many bytes of the body are still to come."""
        try:
            if self.__m_left is None:
                headers = self.__m_request.headers
                self.__m_left = 0
                self.__m_is_lost = HttpServerConstants.HEADER_TRANSFER_ENCODING in headers
                length = headers.get(HttpServerConstants.HEADER_CONTENT_LENGTH, "0")
                self.__m_left = max(0, int(length))
            return self.__m_left
        except ValueError:
            self.__m_is_lost = True
            return 0
        finally:
            pass

    def __m_take(self, limit: int) -> bytes:
        """Read up to limit bytes of the body."""
        try:
            wanted = min(self.__m_look_at_headers(), limit)
            if wanted == 0 or self.__m_is_lost:
                return b""
            self.__m_is_lost = True  # unless all of it arrives
            taken = self.__m_request.rfile.read(wanted)
            self.__m_left = self.__m_look_at_headers() - len(taken)
            self.__m_is_lost = len(taken) < wanted
            return taken
        except Exception:
            raise
        finally:
            pass

    def m_read(self) -> bytes:
        """Return the body, cut one byte over the limit so that the router can refuse it."""
        try:
            return self.__m_take(ApiRouteConstants.MAX_BODY_BYTES + 1)
        except Exception:
            return b""
        finally:
            pass

    def m_discard(self) -> bool:
        """Read and forget the rest, up to a limit; False when the connection still holds some.

        What is left would be taken for the next request, so the connection must then end.
        """
        try:
            budget = HttpServerConstants.MAX_DISCARDED_BODY_BYTES
            while budget > 0:
                piece = self.__m_take(min(budget, HttpServerConstants.DISCARD_PIECE_BYTES))
                if not piece:
                    break
                budget -= len(piece)
            return self.__m_look_at_headers() == 0 and not self.__m_is_lost
        except OSError:  # also the time limit of the request
            return False
        finally:
            pass
