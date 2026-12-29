"""A line of the app for the console that the runtime log keeps too."""

import sys

from src import AppMetadata
from src.diagnostics import RuntimeEventCategory, RuntimeLog


class ConsoleNotice:
    """Prints with the app's name and logs, so a hidden server still leaves the message."""

    @staticmethod
    def s_Info(text: str) -> bool:
        """Print ``text`` to the console and log it as information."""
        try:
            print(f"[{AppMetadata.NAME}] {text}")
            return RuntimeLog.s_Info(text, RuntimeEventCategory.LIFECYCLE)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Warning(text: str) -> bool:
        """Print ``text`` to the error console and log it as a warning."""
        try:
            print(f"[{AppMetadata.NAME}] {text}", file=sys.stderr)
            return RuntimeLog.s_Warning(text, RuntimeEventCategory.LIFECYCLE)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Problem(text: str) -> bool:
        """Print ``text`` to the error console and log it as an error."""
        try:
            print(f"[{AppMetadata.NAME}] {text}", file=sys.stderr)
            return RuntimeLog.s_Error(text, RuntimeEventCategory.LIFECYCLE)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Fatal(text: str, exc: BaseException) -> bool:
        """Print ``text`` to the error console and write it, with the traceback, to disk at once.

        False when there is no log yet; then the console is the only place.
        """
        try:
            print(f"[{AppMetadata.NAME}] {text}", file=sys.stderr)
            is_logged = RuntimeLog.s_Critical(text, RuntimeEventCategory.LIFECYCLE, exc=exc)
            return is_logged and RuntimeLog.s_Flush().m_is_ok()
        except Exception:
            return False
        finally:
            pass
