"""Logs a repeating failure once, for steps that run again every few seconds."""

from src.diagnostics import RuntimeEventCategory, RuntimeLog


class FirstErrorLog:
    """One log entry per step and kind of error; later ones stay silent."""

    def __init__(self) -> None:
        """Nothing is logged yet."""
        try:
            self.__m_logged: set[tuple[str, str]] = set()
        except Exception as exc:
            raise RuntimeError("Failed to initialize FirstErrorLog") from exc
        finally:
            pass

    def m_report(self, message: str, error: BaseException) -> bool:
        """Log message with the error's traceback; False when this kind was logged already."""
        try:
            kind = (message, type(error).__name__)
            if kind in self.__m_logged:
                return False
            self.__m_logged.add(kind)
            return RuntimeLog.s_Error(message, RuntimeEventCategory.LIFECYCLE, exc=error)
        except Exception:
            return False
        finally:
            pass
