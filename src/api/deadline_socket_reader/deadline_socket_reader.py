"""Socket input with a time limit for a whole request, not only for each read."""

import socket
import time
from collections.abc import Callable
from typing import Any


class DeadlineSocketReader(socket.SocketIO):
    """Each read waits idle_timeout_s at most; a request ends request_timeout_s after its start.

    The time of a request runs from its first bytes, so an idle connection only meets the
    idle timeout. The socket keeps the idle timeout between reads, for the answer.
    """

    MSG_TOO_SLOW: str = "The request took too long to arrive"

    def __init__(
        self,
        connection: socket.socket,
        idle_timeout_s: float,
        request_timeout_s: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Read from the connection; no request has begun yet."""
        try:
            super().__init__(connection, "rb")
            self.__m_connection: socket.socket = connection
            self.__m_idle_timeout_s: float = idle_timeout_s
            self.__m_request_timeout_s: float = request_timeout_s
            self.__m_clock: Callable[[], float] = clock
            self.__m_deadline: float | None = None
        except Exception:
            raise
        finally:
            pass

    def m_begin_request(self) -> bool:
        """Forget the last request; the next bytes start the time of a new one."""
        try:
            self.__m_deadline = None
            return True
        except Exception:
            return False
        finally:
            pass

    def readinto(self, b: Any) -> int:  # b: the buffer to fill, named as in SocketIO
        """Receive what has arrived; TimeoutError when the request is out of time."""
        try:
            timeout = self.__m_idle_timeout_s
            if self.__m_deadline is not None:
                remaining = self.__m_deadline - self.__m_clock()
                if remaining <= 0.0:
                    raise TimeoutError(self.MSG_TOO_SLOW)
                timeout = min(timeout, remaining)
            self.__m_connection.settimeout(timeout)
            try:
                count = self.__m_connection.recv_into(b)
            finally:
                self.__m_connection.settimeout(self.__m_idle_timeout_s)
            if self.__m_deadline is None and count > 0:
                self.__m_deadline = self.__m_clock() + self.__m_request_timeout_s
            return count
        except Exception:
            raise
        finally:
            pass
