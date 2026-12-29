"""Answers a failure in words for the user and keeps the exception in the runtime log."""

from typing import TypeVar

from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.runtime_log import RuntimeLog
from src.dsp_core import DspLogSeverity, ServiceResult, StatusCode

Data = TypeVar("Data")


class LoggedFailure:
    """The one way from an exception to a message that the page may show.

    Not for the audio path: it writes to the runtime log.
    """

    MSG_UNEXPECTED: str = "Something went wrong inside the app"
    MSG_ADVICE: str = "Try again; if that does not help, restart the app"

    @staticmethod
    def c_Answer(
        message: str,
        exc: BaseException,
        category: RuntimeEventCategory,
        code: StatusCode,
        data: Data | None,
    ) -> ServiceResult[Data]:
        """Log the exception with the place that called the public method, return the error."""
        try:
            RuntimeLog.s_Write(DspLogSeverity.ERROR, message, category, None, exc, 2)
            return ServiceResult.s_Err(message, code=code, data=data)
        except Exception:
            return ServiceResult.s_Err(message, code=code, data=data)
        finally:
            pass

    @staticmethod
    def s_Answer(
        message: str,
        exc: BaseException,
        category: RuntimeEventCategory = RuntimeEventCategory.GENERAL,
        code: StatusCode = StatusCode.ERROR,
        data: Data | None = None,
    ) -> ServiceResult[Data]:
        """Log the exception and return the message, which says all that the user has to know."""
        try:
            return LoggedFailure.c_Answer(message, exc, category, code, data)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Unexpected(
        exc: BaseException,
        category: RuntimeEventCategory = RuntimeEventCategory.GENERAL,
        what: str = MSG_UNEXPECTED,
        code: StatusCode = StatusCode.ERROR,
        data: Data | None = None,
    ) -> ServiceResult[Data]:
        """Do the same for a failure nobody foresaw: what failed, and what the user can try."""
        try:
            message = f"{what}. {LoggedFailure.MSG_ADVICE}"
            return LoggedFailure.c_Answer(message, exc, category, code, data)
        except Exception:
            raise
        finally:
            pass
