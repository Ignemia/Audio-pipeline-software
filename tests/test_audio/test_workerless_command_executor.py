"""Unit tests for a WorkerCommandExecutor without a worker."""

import threading

from src.audio import CommandExecutorConstants, WorkerCommandExecutor
from src.dsp_core import ServiceResult, StatusCode
from tests.support.executor_test_constants import ExecutorTestConstants


class TestWorkerlessCommandExecutor:
    """Inline execution is the safe default whenever no DSP worker is processing audio."""

    def test_runs_on_caller_thread_and_returns_the_command_result(self) -> None:
        """Verify inline execution runs on caller thread and propagates ServiceResult."""
        try:
            names: list[str] = []

            def command() -> ServiceResult[str]:
                """Record current thread and return success payload."""
                try:
                    names.append(threading.current_thread().name)
                    return ServiceResult.s_Ok(ExecutorTestConstants.RESULT_OK)
                except Exception:
                    raise
                finally:
                    pass

            res = WorkerCommandExecutor().m_execute(command)
            assert res.m_is_ok() and res.m_get_data() == ExecutorTestConstants.RESULT_OK
            assert names == [threading.current_thread().name]
        except Exception:
            raise
        finally:
            pass

    def test_exception_becomes_error_result(self, logged_failures: list[str]) -> None:
        """Verify command exceptions map cleanly into ERROR ServiceResult messages."""
        try:

            def command() -> ServiceResult[str]:
                """Raise deterministic RuntimeError."""
                try:
                    raise RuntimeError(ExecutorTestConstants.MSG_BOOM)
                finally:
                    pass

            res = WorkerCommandExecutor().m_execute(command)
            assert res.m_is_err() and res.m_get_code() == StatusCode.ERROR
            assert CommandExecutorConstants.MSG_COMMAND_FAILED in res.m_get_message()
            assert any(ExecutorTestConstants.MSG_BOOM in entry for entry in logged_failures)
        except Exception:
            raise
        finally:
            pass
