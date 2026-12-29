"""Writes exceptions that nobody caught to the log before the process or the thread ends."""

import sys
import threading
from collections.abc import Callable
from types import TracebackType


class UnhandledExceptionHooks:
    """Takes the place of the hooks of Python and calls them afterwards."""

    LOCATION_UNKNOWN: str = "unknown:0 unknown"

    def __init__(
        self,
        write_entry: Callable[[str, BaseException, str, dict[str, object]], bool],
        run_flush: Callable[[], object],
    ) -> None:
        """write_entry gets message, exception, place and fields; run_flush writes them to disk."""
        try:
            self.__m_write_entry: Callable[
                [str, BaseException, str, dict[str, object]], bool
            ] = write_entry
            self.__m_run_flush: Callable[[], object] = run_flush
            self.__m_previous: Callable[..., object] | None = None
            self.__m_previous_of_threads: Callable[..., object] | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize UnhandledExceptionHooks") from exc
        finally:
            pass

    @staticmethod
    def c_RaiseLocation(trace: TracebackType | None) -> str:
        """Return 'module:line function' of the place where an exception was raised."""
        try:
            if trace is None:
                return UnhandledExceptionHooks.LOCATION_UNKNOWN
            while trace.tb_next is not None:
                trace = trace.tb_next
            frame = trace.tb_frame
            module = str(frame.f_globals.get("__name__", "?"))
            return f"{module}:{trace.tb_lineno} {frame.f_code.co_name}"
        except Exception:
            return UnhandledExceptionHooks.LOCATION_UNKNOWN
        finally:
            pass

    def m_install(self) -> bool:
        """Take over both hooks (idempotent)."""
        try:
            if self.__m_previous is not None:
                return True
            self.__m_previous = sys.excepthook
            self.__m_previous_of_threads = threading.excepthook
            sys.excepthook = self.m_handle  # type: ignore[assignment]
            threading.excepthook = self.m_handle_of_thread  # type: ignore[assignment]
            return True
        except Exception:
            return False
        finally:
            pass

    def m_remove(self) -> bool:
        """Put the earlier hooks back; True when they had been replaced."""
        try:
            if self.__m_previous is None or self.__m_previous_of_threads is None:
                return False
            sys.excepthook = self.__m_previous  # type: ignore[assignment]
            threading.excepthook = self.__m_previous_of_threads  # type: ignore[assignment]
            self.__m_previous = self.__m_previous_of_threads = None
            return True
        except Exception:
            return False
        finally:
            pass

    def m_handle(
        self, exc_type: type[BaseException], exc: BaseException, trace: TracebackType | None
    ) -> bool:
        """Main thread: write the entry to disk at once, then call the earlier hook."""
        try:
            message = "Unhandled exception in main thread"
            self.__m_write_entry(message, exc, self.c_RaiseLocation(trace), {})
            self.__m_run_flush()
            if self.__m_previous is not None:
                self.__m_previous(exc_type, exc, trace)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_handle_of_thread(self, args: threading.ExceptHookArgs) -> bool:
        """Another thread: write the entry with the name of the thread, then the earlier hook."""
        try:
            name = args.thread.name if args.thread is not None else "?"
            if args.exc_value is not None:
                self.__m_write_entry(
                    f"Unhandled exception in thread {name}",
                    args.exc_value,
                    self.c_RaiseLocation(args.exc_traceback),
                    {"thread": name},
                )
            if self.__m_previous_of_threads is not None:
                self.__m_previous_of_threads(args)
            return True
        except Exception:
            return False
        finally:
            pass
