"""A line of the app for the console that the runtime log keeps too."""

import sys
from typing import TextIO

from src import AppMetadata
from src.diagnostics import RuntimeEventCategory, RuntimeLog


class ConsoleNotice:
    """Logs, then prints with the app's name, so a hidden server still leaves the message."""

    @staticmethod
    def c_Print(text: str, stream: TextIO) -> bool:
        """Print ``text`` with the app's name; a character the stream cannot show is replaced.

        Output sent to a file is written in the system code page, which lacks many letters.
        """
        try:
            encoding = getattr(stream, "encoding", None) or "utf-8"
            line = f"[{AppMetadata.NAME}] {text}"
            print(line.encode(encoding, errors="replace").decode(encoding), file=stream)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Info(text: str) -> bool:
        """Log ``text`` as information and print it to the console."""
        try:
            is_logged = RuntimeLog.s_Info(text, RuntimeEventCategory.LIFECYCLE)
            ConsoleNotice.c_Print(text, sys.stdout)
            return is_logged
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Warning(text: str) -> bool:
        """Log ``text`` as a warning and print it to the error console."""
        try:
            is_logged = RuntimeLog.s_Warning(text, RuntimeEventCategory.LIFECYCLE)
            ConsoleNotice.c_Print(text, sys.stderr)
            return is_logged
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Problem(text: str, cause: str = "") -> bool:
        """Log ``text`` as an error, with its technical cause, and print it to the error console."""
        try:
            category = RuntimeEventCategory.LIFECYCLE
            is_logged = (
                RuntimeLog.s_Error(text, category, cause=cause)
                if cause
                else RuntimeLog.s_Error(text, category)
            )
            ConsoleNotice.c_Print(text, sys.stderr)
            return is_logged
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Fatal(text: str, exc: BaseException) -> bool:
        """Write ``text``, with the traceback, to disk at once and print it to the error console.

        False when there is no log yet; then the console is the only place and gets the cause too.
        """
        try:
            is_logged = RuntimeLog.s_Critical(text, RuntimeEventCategory.LIFECYCLE, exc=exc)
            is_written = is_logged and RuntimeLog.s_Flush().m_is_ok()
            ConsoleNotice.c_Print(text if is_written else f"{text} ({exc})", sys.stderr)
            return is_written
        except Exception:
            return False
        finally:
            pass
