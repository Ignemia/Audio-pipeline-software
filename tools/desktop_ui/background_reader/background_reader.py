"""Reads files in a second thread, so that the window never waits for them."""

import threading
from collections.abc import Callable
from typing import Any


class BackgroundReader:
    """Only the newest result is handed over: a slow window skips the ones before.

    The thread never touches a control. on_news is called in it after every result.
    """

    EVERY_SECONDS: float = 1.5
    END_SECONDS: float = 5.0  # to wait for the last reading

    def __init__(self, on_news: Callable[[], Any] = bool) -> None:
        """Nothing is read before m_start."""
        try:
            self.__m_on_news: Callable[[], Any] = on_news
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_again: threading.Event = threading.Event()
            self.__m_end: threading.Event = threading.Event()
            self.__m_thread: threading.Thread | None = None
            self.__m_result: Any = None
            self.m_problem: str = ""  # why the last reading failed
        except Exception as exc:
            raise RuntimeError("Failed to initialize BackgroundReader") from exc
        finally:
            pass

    def m_start(self, read: Callable[[], Any]) -> bool:
        """Begin to read again and again; False when it already does."""
        try:
            if self.__m_thread is not None:
                return False
            self.__m_end.clear()
            self.__m_thread = threading.Thread(target=self.__m_work, args=(read,), daemon=True)
            self.__m_thread.start()
            return True
        except RuntimeError:
            self.__m_thread = None
            raise
        finally:
            pass

    def __m_work(self, read: Callable[[], Any]) -> bool:
        """Read until the end; a failed reading is tried again at the next time."""
        try:
            while not self.__m_end.is_set():
                self.__m_again.clear()
                try:
                    result = read()
                    with self.__m_lock:
                        self.__m_result, self.m_problem = result, ""
                except Exception as exc:  # a file may be written at this moment
                    self.m_problem = f"{type(exc).__name__}: {exc}"
                self.__m_on_news()
                self.__m_again.wait(self.EVERY_SECONDS)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_newest(self) -> Any | None:
        """Return a result that was not handed over yet, or None."""
        try:
            with self.__m_lock:
                result, self.__m_result = self.__m_result, None
            return result
        except Exception:
            return None
        finally:
            pass

    def m_hurry(self) -> bool:
        """Read now: something else was picked."""
        try:
            self.__m_again.set()
            return self.__m_thread is not None
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """End the thread; False when it still reads."""
        try:
            thread, self.__m_thread = self.__m_thread, None
            self.__m_end.set()
            self.__m_again.set()
            if thread is not None:
                thread.join(self.END_SECONDS)
            return thread is None or not thread.is_alive()
        except RuntimeError:
            return False
        finally:
            pass
