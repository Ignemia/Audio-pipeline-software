"""Stops the parts of the app one by one and remembers which of them did not end well."""

from collections.abc import Callable
from typing import Any

from src.app.console_notice import ConsoleNotice
from src.app.launcher_constants import LauncherConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult


class PartStopper:
    """One run of the app's stop; a part that fails does not keep the next ones running."""

    def __init__(self) -> None:
        """Nothing was stopped yet."""
        try:
            self.__m_problems: list[str] = []
        except Exception as exc:
            raise RuntimeError("Failed to initialize PartStopper") from exc
        finally:
            pass

    def m_stop_part(self, part: str, stop: Callable[[], ServiceResult[Any] | bool]) -> bool:
        """Call stop; report part when it answers False or an error, or raises."""
        try:
            result = stop()
            if isinstance(result, ServiceResult):
                return result.m_is_ok() or self.__m_report(part, result.m_get_message())
            return result or self.__m_report(part, LauncherConstants.MSG_STILL_RUNNING)
        except Exception as exc:
            return self.__m_report(part, LauncherConstants.MSG_INNER_ERROR, str(exc))
        finally:
            pass

    def __m_report(self, part: str, reason: str, cause: str = "") -> bool:
        """Print, log and keep one problem, its cause only in the log; always False."""
        try:
            problem = LauncherConstants.MSG_PART_NOT_STOPPED.format(part=part, reason=reason)
            self.__m_problems.append(problem)
            ConsoleNotice.s_Problem(problem, cause)
            return False
        except Exception:
            return False
        finally:
            pass

    def m_get_result(self) -> ServiceResult[bool]:
        """Return OK when every part ended, else an error that names the others."""
        try:
            if self.__m_problems:
                return ServiceResult.s_Err("; ".join(self.__m_problems), data=False)
            return ServiceResult.s_Ok(True, LauncherConstants.MSG_STOPPED)
        except Exception as exc:
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_STOP_ERR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
        finally:
            pass
