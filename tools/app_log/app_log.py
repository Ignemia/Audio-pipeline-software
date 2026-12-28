"""The log of the desktop apps: errors, warnings and debug lines with their call stacks."""

import faulthandler
import sys
import time
from pathlib import Path
from typing import IO, Any, TypeVar

from src.diagnostics.enums import RuntimeEventCategory, RuntimeLogSeverity
from src.diagnostics.runtime_log import RuntimeLog

T = TypeVar("T")


class AppLog:
    """RuntimeLog for a window and its trainings, each a process with a folder of its own.

    Before s_Begin nothing is kept, so a test or another program that uses the same classes
    writes no files. An error that a method answers with a usual value is written as a warning,
    because nobody else will see it. The same one again within REPEAT_SECONDS is only counted:
    a window reads the same files many times a minute.
    """

    FOLDER: str = "logs"
    NATIVE: str = "native_crash.txt"  # what Python says when a library takes the process down
    PATTERN: str = "run-*.log*"
    KEEP: int = 24  # files of each folder
    FLUSH_SECONDS: float = 2.0  # what a killed process loses at most
    REPEAT_SECONDS: float = 60.0
    CALLERS: int = 8  # who called the method that answered an error
    __s_m_seen: dict[tuple[str, int, str], tuple[float, int]] = {}
    __s_m_native: IO[str] | None = None

    @staticmethod
    def s_Begin(root: Path, part: str) -> Path | None:
        """Keep everything from now on, in <root>/logs/<part>; None when that is impossible."""
        try:
            folder = Path(root) / AppLog.FOLDER / part
            folder.mkdir(parents=True, exist_ok=True)
            old = sorted(folder.glob(AppLog.PATTERN), key=lambda path: path.stat().st_mtime)
            for path in old[: max(0, len(old) - AppLog.KEEP + 1)]:
                path.unlink(missing_ok=True)
            made = RuntimeLog.s_Configure(True, folder, AppLog.FLUSH_SECONDS)
            RuntimeLog.s_Start()
            AppLog.__s_m_seen = {}
            AppLog.__s_m_native = open(folder / AppLog.NATIVE, "a", encoding="utf-8")  # noqa: SIM115
            faulthandler.enable(AppLog.__s_m_native)
            AppLog.s_Info(f"{part} begins", python=sys.version.split()[0], command=sys.argv)
            return made.m_get_data()
        except Exception as exc:
            print(f"no log can be kept: {exc}", flush=True)
            return None
        finally:
            pass

    @staticmethod
    def s_End() -> bool:
        """Write what is left and keep nothing more."""
        try:
            native, AppLog.__s_m_native = AppLog.__s_m_native, None
            if native is not None:
                faulthandler.disable()
                native.close()
            return RuntimeLog.s_Shutdown().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Write(
        severity: RuntimeLogSeverity, message: str, fields: dict[str, Any],
        exc: BaseException | None = None,
    ) -> bool:
        """Keep a line; the place that is named is the one that called s_Debug and so on."""
        try:
            return RuntimeLog.s_Write(
                severity, message, RuntimeEventCategory.GENERAL, fields, exc, 2)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Debug(message: str, **fields: Any) -> bool:
        """Something that helps to follow what happened."""
        try:
            return AppLog.s_Write(RuntimeLogSeverity.DEBUG, message, fields)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Info(message: str, **fields: Any) -> bool:
        """A step of the normal course."""
        try:
            return AppLog.s_Write(RuntimeLogSeverity.INFO, message, fields)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Warning(message: str, **fields: Any) -> bool:
        """Something is not as it should be, and the work goes on."""
        try:
            return AppLog.s_Write(RuntimeLogSeverity.WARNING, message, fields)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Error(message: str, exc: BaseException | None = None, **fields: Any) -> bool:
        """Something failed."""
        try:
            return AppLog.s_Write(RuntimeLogSeverity.ERROR, message, fields, exc)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Handled(exc: BaseException, instead: T) -> T:
        """Return the value that a method gives instead of an unexpected error; a warning."""
        try:
            AppLog.s_Answer(RuntimeLogSeverity.WARNING, exc)
            return instead
        except Exception:
            return instead
        finally:
            pass

    @staticmethod
    def s_Expected(exc: BaseException, instead: T) -> T:
        """Return the value for an error that belongs to the course, as of a file not yet there."""
        try:
            AppLog.s_Answer(RuntimeLogSeverity.DEBUG, exc)
            return instead
        except Exception:
            return instead
        finally:
            pass

    @staticmethod
    def s_Failed(exc: BaseException, words: str = "") -> bool:
        """An error that a method tells its caller or the window; kept as an error.

        With words it is printed too, for the text file that a training leaves beside its folder.
        """
        try:
            if words:
                print(f"{words}: {exc}", flush=True)
            return AppLog.s_Answer(RuntimeLogSeverity.ERROR, exc)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Answer(severity: RuntimeLogSeverity, exc: BaseException) -> bool:
        """Write an error that ends here, once in a while when it comes again and again."""
        try:
            if not RuntimeLog.s_IsEnabled(severity):
                return False
            frame = sys._getframe(2)  # noqa: SLF001
            key = (frame.f_code.co_filename, frame.f_lineno, type(exc).__name__)
            now = time.monotonic()
            last, count = AppLog.__s_m_seen.get(key, (float("-inf"), 0))
            if now - last < AppLog.REPEAT_SECONDS:
                AppLog.__s_m_seen[key] = (last, count + 1)
                return False
            AppLog.__s_m_seen[key] = (now, 0)
            callers, above = [], frame.f_back
            while above is not None and len(callers) < AppLog.CALLERS:
                place = Path(above.f_code.co_filename).stem
                callers.append(f"{place}:{above.f_lineno} {above.f_code.co_name}")
                above = above.f_back
            fields = {"callers": " < ".join(callers), "again": count}
            return RuntimeLog.s_Write(
                severity, f"{type(exc).__name__}: {exc}", RuntimeEventCategory.GENERAL,
                fields, exc, 2)
        except Exception:
            return False
        finally:
            pass
