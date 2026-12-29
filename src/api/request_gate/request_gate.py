"""Lets REST requests in while the server runs and waits for the ones in progress at its end."""

import threading


class RequestGate:
    """Counts the REST requests in progress; once closed it lets no other one in.

    Request threads outlive the server socket, so without the gate an open connection could still
    start the microphone after the app has stopped it.
    """

    def __init__(self) -> None:
        """Start open and empty; a server that starts again gets a new gate."""
        try:
            self.__m_change: threading.Condition = threading.Condition()
            self.__m_is_open: bool = True
            self.__m_in_progress: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize RequestGate") from exc
        finally:
            pass

    def m_enter(self) -> bool:
        """Count one request in; False once the gate is closed. Every True needs an m_leave."""
        try:
            with self.__m_change:
                if self.__m_is_open:
                    self.__m_in_progress += 1
                return self.__m_is_open
        except Exception:
            return False
        finally:
            pass

    def m_leave(self) -> bool:
        """Count one request out."""
        try:
            with self.__m_change:
                self.__m_in_progress -= 1
                self.__m_change.notify_all()
                return True
        except Exception:
            return False
        finally:
            pass

    def m_close(self, timeout_s: float) -> bool:
        """Let no request in any more; False when one is still in progress after timeout_s."""
        try:
            with self.__m_change:
                self.__m_is_open = False
                return self.__m_change.wait_for(lambda: self.__m_in_progress == 0, timeout_s)
        except Exception:
            return False
        finally:
            pass
