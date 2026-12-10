"""One immutable runtime log entry, stamped inside the buffer lock."""

from typing import Any

from src.diagnostics.enums import RuntimeEventCategory, RuntimeLogSeverity


class RuntimeLogRecord:
    """Immutable log entry; seq and the two timestamps are assigned under the buffer lock."""

    __slots__ = (
        "__m_seq",
        "__m_wall_ns",
        "__m_mono_ns",
        "__m_severity",
        "__m_category",
        "__m_thread_name",
        "__m_location",
        "__m_message",
        "__m_fields",
        "__m_stack",
    )

    def __init__(
        self,
        seq: int,
        wall_ns: int,
        mono_ns: int,
        severity: RuntimeLogSeverity,
        category: RuntimeEventCategory,
        thread_name: str,
        location: str,
        message: str,
        fields: dict[str, Any],
        stack: tuple[str, ...],
    ) -> None:
        """Store every field; nothing is mutated afterwards."""
        try:
            self.__m_seq: int = seq
            self.__m_wall_ns: int = wall_ns
            self.__m_mono_ns: int = mono_ns
            self.__m_severity: RuntimeLogSeverity = severity
            self.__m_category: RuntimeEventCategory = category
            self.__m_thread_name: str = thread_name
            self.__m_location: str = location
            self.__m_message: str = message
            self.__m_fields: dict[str, Any] = fields
            self.__m_stack: tuple[str, ...] = stack
        except Exception:
            raise
        finally:
            pass

    def m_sort_key(self) -> tuple[int, int]:
        """Return (mono_ns, seq): the order in which entries were added."""
        try:
            return (self.__m_mono_ns, self.__m_seq)
        except Exception:
            return (0, 0)
        finally:
            pass

    def m_get_seq(self) -> int:
        """Return the global sequence number."""
        try:
            return self.__m_seq
        except Exception:
            return 0
        finally:
            pass

    def m_get_wall_ns(self) -> int:
        """Return the wall-clock timestamp in nanoseconds since the epoch."""
        try:
            return self.__m_wall_ns
        except Exception:
            return 0
        finally:
            pass

    def m_get_severity(self) -> RuntimeLogSeverity:
        """Return the severity."""
        try:
            return self.__m_severity
        except Exception:
            return RuntimeLogSeverity.ERROR
        finally:
            pass

    def m_get_category(self) -> RuntimeEventCategory:
        """Return the category."""
        try:
            return self.__m_category
        except Exception:
            return RuntimeEventCategory.GENERAL
        finally:
            pass

    def m_get_thread_name(self) -> str:
        """Return the name of the logging thread."""
        try:
            return self.__m_thread_name
        except Exception:
            return ""
        finally:
            pass

    def m_get_location(self) -> str:
        """Return 'module:line function' of the caller."""
        try:
            return self.__m_location
        except Exception:
            return ""
        finally:
            pass

    def m_get_message(self) -> str:
        """Return the message text."""
        try:
            return self.__m_message
        except Exception:
            return ""
        finally:
            pass

    def m_get_fields(self) -> dict[str, Any]:
        """Return the key/value fields."""
        try:
            return self.__m_fields
        except Exception:
            return {}
        finally:
            pass

    def m_get_stack(self) -> tuple[str, ...]:
        """Return the formatted call stack or exception traceback fragments."""
        try:
            return self.__m_stack
        except Exception:
            return ()
        finally:
            pass
