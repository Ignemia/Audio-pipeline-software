"""Raw sounddevice-like stream that is asked for its state while it is being closed."""

import threading
from collections.abc import Callable


class ClosingRaceStream:
    """Stand-in for sounddevice.OutputStream: close() starts a state query on another thread.

    m_freed_reads counts reads of `active` between the start and the end of close(), the time in
    which PortAudio frees the stream.
    """

    QUERY_HEAD_START_S: float = 0.2

    def __init__(self) -> None:
        """Start as a running stream without a query."""
        try:
            self.m_query: Callable[[], bool] | None = None
            self.m_thread: threading.Thread | None = None
            self.m_answers: list[bool] = []
            self.m_freed_reads: int = 0
            self.__m_closing: bool = False
            self.__m_closed: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_read_active(self) -> bool:
        """Return the running state like sounddevice; count a read during close()."""
        try:
            if self.__m_closing:
                self.m_freed_reads += 1
            return not self.__m_closed
        except Exception:
            raise
        finally:
            pass

    def __m_ask(self) -> bool:
        """Thread body: ask for the state once and keep the answer."""
        try:
            if self.m_query is None:
                return False
            self.m_answers.append(self.m_query())
            return True
        except Exception:
            raise
        finally:
            pass

    def m_free(self, ignore_errors: bool = True) -> bool:
        """Free the stream while another thread asks for its state; it never fails."""
        try:
            _ = ignore_errors
            self.__m_closing = True
            self.m_thread = threading.Thread(target=self.__m_ask, daemon=True)
            self.m_thread.start()
            self.m_thread.join(self.QUERY_HEAD_START_S)
            self.__m_closed = True
            self.__m_closing = False
            return True
        except Exception:
            raise
        finally:
            pass

    # the names sounddevice gives them
    active = property(m_read_active)
    close = m_free
