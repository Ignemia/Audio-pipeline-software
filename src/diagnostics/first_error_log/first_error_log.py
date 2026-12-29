"""Logs a repeating failure once, for steps that run again every few seconds."""

from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.runtime_log import RuntimeLog


class FirstErrorLog:
    """One log entry per step and kind of error; later ones stay silent."""

    def __init__(self, category: RuntimeEventCategory) -> None:
        """Nothing is logged yet; category is that of every entry."""
        try:
            self.__m_category: RuntimeEventCategory = category
            self.__m_logged: set[tuple[str, str]] = set()
        except Exception as exc:
            raise RuntimeError("Failed to initialize FirstErrorLog") from exc
        finally:
            pass

    def m_forget(self) -> bool:
        """Start again: the next failure is news, because the step worked or began anew."""
        try:
            self.__m_logged.clear()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_report(self, message: str, error: BaseException | None = None) -> bool:
        """Log message with the error's traceback; False when this kind was logged already."""
        try:
            kind = (message, type(error).__name__)
            if kind in self.__m_logged:
                return False
            self.__m_logged.add(kind)
            return RuntimeLog.s_Error(message, self.__m_category, exc=error)
        except Exception:
            return False
        finally:
            pass
