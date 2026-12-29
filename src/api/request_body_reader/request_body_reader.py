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
            self.__m_status: int = HttpServerConstants.HTTP_OK  # else: why the body is no use
        except Exception:
            raise
        finally:
            pass

    def __m_look_at_headers(self) -> int:
        """Return how many bytes of the body are still to come."""
        try:
            if self.__m_left is None:
                self.__m_left = 0
                headers = self.__m_request.headers
                lengths = set(headers.get_all(HttpServerConstants.HEADER_CONTENT_LENGTH, ["0"]))
                length = lengths.pop().strip()
                if HttpServerConstants.HEADER_TRANSFER_ENCODING in headers:
                    self.__m_status = HttpServerConstants.HTTP_LENGTH_REQUIRED
                elif lengths or not (length.isascii() and length.isdigit()):
                    self.__m_status = HttpServerConstants.HTTP_BAD_REQUEST
                else:
                    self.__m_left = int(length)
            return self.__m_left
        except ValueError:  # a number of thousands of digits
            self.__m_status = HttpServerConstants.HTTP_BAD_REQUEST
            return 0
        finally:
            pass

    def __m_take(self, limit: int) -> bytes:
        """Read up to limit bytes of the body; nothing after a failure."""
        try:
            wanted = min(self.__m_look_at_headers(), limit)
            if wanted == 0 or self.__m_status != HttpServerConstants.HTTP_OK:
                return b""
            self.__m_status = HttpServerConstants.HTTP_BAD_REQUEST  # unless all of it arrives
            taken = self.__m_request.rfile.read(wanted)
            self.__m_left = self.__m_look_at_headers() - len(taken)
            if len(taken) == wanted:
                self.__m_status = HttpServerConstants.HTTP_OK
            return taken
        except TimeoutError:
            self.__m_status = HttpServerConstants.HTTP_REQUEST_TIMEOUT
            return b""
        except OSError:  # the client is gone
            return b""
        finally:
            pass

    def m_read(self) -> tuple[int, bytes]:
        """Return HTTP 200 and the body, or the HTTP status that says why there is none.

        A body over the limit is cut one byte after it, so that the router can refuse it.
        """
        try:
            body = self.__m_take(ApiRouteConstants.MAX_BODY_BYTES + 1)
            is_whole = self.__m_status == HttpServerConstants.HTTP_OK
            return (self.__m_status, body if is_whole else b"")
        except Exception:
            return (HttpServerConstants.HTTP_BAD_REQUEST, b"")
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
            is_known = self.__m_status == HttpServerConstants.HTTP_OK
            return is_known and self.__m_look_at_headers() == 0
        except Exception:
            return False
        finally:
            pass
