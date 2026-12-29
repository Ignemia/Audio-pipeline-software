"""An exception reaches the log, and the user gets words instead of it."""

from src.audio import CommandExecutorConstants, WorkerCommandExecutor
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode

DETAIL = "PaErrorCode -9999"


class TestLoggedFailure:
    """Every failure that the page may show goes through LoggedFailure."""

    @staticmethod
    def c_Break() -> ServiceResult[bool]:
        """Stand in for a command that raises."""
        try:
            raise OSError(DETAIL)
        except OSError:
            raise
        finally:
            pass

    def test_the_message_is_plain_and_the_exception_is_logged(
        self, logged_failures: list[str]
    ) -> None:
        """A failure nobody foresaw also says what to do."""
        try:
            told: ServiceResult[bool] = LoggedFailure.s_Answer(
                "No disk", OSError(DETAIL), RuntimeEventCategory.API, StatusCode.CONFLICT, False
            )
            assert (told.m_get_message(), told.m_get_code()) == ("No disk", StatusCode.CONFLICT)
            assert told.m_is_err() and told.m_get_data() is False
            unforeseen: ServiceResult[bool] = LoggedFailure.s_Unexpected(OSError(DETAIL))
            text = unforeseen.m_get_message()
            assert text == f"{LoggedFailure.MSG_UNEXPECTED}. {LoggedFailure.MSG_ADVICE}"
            assert logged_failures == [f"No disk | {DETAIL} | None", f"{text} | {DETAIL} | None"]
        except Exception:
            raise
        finally:
            pass

    def test_a_command_that_raises_is_logged_by_the_thread_that_waits(
        self, logged_failures: list[str]
    ) -> None:
        """The answer to a change of the running audio holds no exception text."""
        try:
            answer = WorkerCommandExecutor().m_execute(self.c_Break)
            assert answer.m_get_message() == CommandExecutorConstants.MSG_COMMAND_FAILED
            assert logged_failures == [f"{answer.m_get_message()} | {DETAIL} | None"]
        except Exception:
            raise
        finally:
            pass
