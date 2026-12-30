"""Unit tests for the static RuntimeLog facade (severity filter, sync, shutdown, hooks)."""

import re
import sys
import threading
import time
from functools import partial
from pathlib import Path

import pytest

from src.diagnostics import DiagnosticsConstants, RuntimeEventCategory, RuntimeLog, RuntimeLogBuffer
from src.diagnostics.runtime_log import runtime_log
from src.diagnostics.runtime_log_file_writer import RuntimeLogFileWriter
from src.diagnostics.runtime_log_flush_worker import RuntimeLogFlushWorker
from src.dsp_core import DspLogSeverity, ServiceResult

SHORT_WAIT_S: float = 0.05
CLOSE_GUARD_S: float = 5.0  # only reached when the close hangs
HANG_GUARD_S: float = 30.0


class TestRuntimeLog:
    """T-4003-04 / 05 / 06 / 22 / 23: filter, standard format, periodic sync, final push, hooks."""

    @staticmethod
    def c_ReadAll(logs: Path) -> str:
        """Concatenate every log part in the directory (oldest rotation first)."""
        try:
            parts = sorted(logs.glob("run-*.log*"), reverse=True)
            return "".join(p.read_text(encoding="utf-8") for p in parts)
        except Exception:
            return ""
        finally:
            pass

    def test_without_dev_only_debug_error_critical_with_stacks(self, tmp_path: Path) -> None:
        """INFO/WARNING are skipped; DEBUG/ERROR/CRITICAL are kept with call stacks."""
        try:
            RuntimeLog.s_Configure(False, tmp_path / "logs", flush_interval_s=60.0)
            assert not RuntimeLog.s_Info("skipped info")
            assert not RuntimeLog.s_Warning("skipped warning")
            assert RuntimeLog.s_Debug("kept debug", RuntimeEventCategory.PROBE, k=1)
            try:
                raise ValueError("kaboom")
            except ValueError as exc:
                assert RuntimeLog.s_Error("kept error", RuntimeEventCategory.ENGINE, exc=exc)
            assert RuntimeLog.s_Error("error without exception")
            assert RuntimeLog.s_Critical("kept critical")
            assert RuntimeLog.s_Flush().m_is_ok()
            text = self.c_ReadAll(tmp_path / "logs")
            assert "skipped" not in text
            assert "kept debug" in text and "k=1" in text
            assert "ValueError: kaboom" in text
            assert text.count("    File ") >= 3
            assert "error without exception" in text
            assert "test_without_dev_only_debug_error_critical_with_stacks" in text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_dev_keeps_every_severity_in_standard_format(self, tmp_path: Path) -> None:
        """With dev mode every severity is written and each entry starts with the layout."""
        try:
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=60.0)
            for call in (RuntimeLog.s_Debug, RuntimeLog.s_Info, RuntimeLog.s_Warning):
                assert call("hello", RuntimeEventCategory.API)
            assert RuntimeLog.s_Error("bad")
            assert RuntimeLog.s_Critical("worse")
            RuntimeLog.s_Flush()
            text = self.c_ReadAll(tmp_path / "logs")
            headers = [ln for ln in text.split("\n") if ln and not ln.startswith(" ")]
            assert len(headers) == 5
            rx = re.compile(
                r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}[+-]\d{4} "
                r"(DEBUG|INFO|WARNING|ERROR|CRITICAL) +\[[^\]]+\] [A-Z]+ \S+ \S+ - "
            )
            assert all(rx.match(h) for h in headers)
            assert [h.split()[2] for h in headers] == [
                "DEBUG",
                "INFO",
                "WARNING",
                "ERROR",
                "CRITICAL",
            ]
            assert RuntimeLog.s_IsEnabled(DspLogSeverity.INFO)
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_periodic_flush_writes_and_clears_ram(self, tmp_path: Path) -> None:
        """With a short interval the thread writes entries and the buffered count returns to 0."""
        try:
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=0.05)
            assert RuntimeLog.s_Start()
            RuntimeLog.s_Info("periodic entry")
            deadline = time.monotonic() + 2.0
            while time.monotonic() < deadline and "periodic entry" not in self.c_ReadAll(
                tmp_path / "logs"
            ):
                time.sleep(0.02)
            assert "periodic entry" in self.c_ReadAll(tmp_path / "logs")
            time.sleep(0.15)
            status = RuntimeLog.s_GetStatusDict()
            assert status["buffered"] == 0 and status["staged"] == 0
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_shutdown_is_the_final_push(self, tmp_path: Path) -> None:
        """s_Shutdown writes everything buffered, stops the thread and disables later calls."""
        try:
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            assert RuntimeLog.s_Start()
            RuntimeLog.s_Info("buffered until exit")
            assert "buffered until exit" not in self.c_ReadAll(tmp_path / "logs")
            assert RuntimeLog.s_Shutdown().m_is_ok()
            assert "buffered until exit" in self.c_ReadAll(tmp_path / "logs")
            assert not RuntimeLog.s_Info("after shutdown")
            assert "RuntimeLogFlush" not in [t.name for t in threading.enumerate()]
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_a_log_thread_that_does_not_end_is_an_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """NEW-67: the last lines are written, but the close is not called clean."""
        try:
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            RuntimeLog.s_Info("buffered until exit")
            stop = RuntimeLogFlushWorker.m_stop

            def stop_but_say_no(worker: RuntimeLogFlushWorker, timeout_s: float) -> bool:
                """Stop the thread, but answer that it is still there."""
                try:
                    stop(worker, timeout_s)
                    return False
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(RuntimeLogFlushWorker, "m_stop", stop_but_say_no)
            closed = RuntimeLog.s_Shutdown()
            assert closed.m_get_message() == DiagnosticsConstants.MSG_LOG_THREAD_STUCK
            assert closed.m_is_err()
            assert "buffered until exit" in self.c_ReadAll(tmp_path / "logs")
        except Exception:
            raise
        finally:
            monkeypatch.undo()
            RuntimeLog.s_Shutdown()

    @pytest.mark.parametrize("is_last_write", [False, True])
    def test_a_write_that_hangs_does_not_hold_up_the_close(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, is_last_write: bool
    ) -> None:
        """The close waited forever: for the stuck thread (NEW-78), in its own write (NEW-83)."""
        is_writing, release = threading.Event(), threading.Event()
        closed: list[ServiceResult[int]] = []
        closer = threading.Thread(
            target=lambda: closed.append(RuntimeLog.s_Shutdown()), daemon=True
        )

        def c_Hang(_writer: RuntimeLogFileWriter, _text: str) -> ServiceResult[int]:
            """Stand in for a disk that does not answer."""
            try:
                is_writing.set()
                release.wait(HANG_GUARD_S)
                return ServiceResult.s_Err("released by the test")
            except Exception:
                raise
            finally:
                pass

        try:
            monkeypatch.setattr(RuntimeLogFileWriter, "m_write_batch", c_Hang)
            monkeypatch.setattr(RuntimeLog, "JOIN_TIMEOUT_S", SHORT_WAIT_S)
            monkeypatch.setattr(DiagnosticsConstants, "LOG_WRITE_WAIT_S", SHORT_WAIT_S)
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            assert RuntimeLog.s_Start()
            if is_last_write:
                RuntimeLog.s_Info("buffered until exit")
            else:
                RuntimeLog.s_Critical("wakes the writer")
                assert is_writing.wait(HANG_GUARD_S)
            closer.start()
            closer.join(CLOSE_GUARD_S)
            assert not closer.is_alive(), "the close waits for the stuck write"
            assert closed[0].m_get_message() == DiagnosticsConstants.MSG_LOG_BUSY
            assert closed[0].m_is_err()
        except Exception:
            raise
        finally:
            release.set()
            if closer.ident is not None:
                closer.join(HANG_GUARD_S)
            monkeypatch.undo()
            RuntimeLog.s_Shutdown()

    def test_the_last_lines_follow_a_write_that_runs_at_the_close(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """NEW-83: a slow but healthy disk gets both writes."""
        is_writing, release = threading.Event(), threading.Event()
        closed: list[ServiceResult[int]] = []
        closer = threading.Thread(
            target=lambda: closed.append(RuntimeLog.s_Shutdown()), daemon=True
        )
        write = RuntimeLogFileWriter.m_write_batch

        def c_WriteSlowly(writer: RuntimeLogFileWriter, text: str) -> ServiceResult[int]:
            """Write only after the test lets go."""
            try:
                is_writing.set()
                release.wait(HANG_GUARD_S)
                return write(writer, text)
            except Exception:
                raise
            finally:
                pass

        try:
            monkeypatch.setattr(RuntimeLogFileWriter, "m_write_batch", c_WriteSlowly)
            monkeypatch.setattr(RuntimeLog, "JOIN_TIMEOUT_S", HANG_GUARD_S)
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            assert RuntimeLog.s_Start()
            RuntimeLog.s_Critical("wakes the writer")
            assert is_writing.wait(HANG_GUARD_S)
            RuntimeLog.s_Info("buffered until exit")
            closer.start()
            release.set()
            closer.join(HANG_GUARD_S)
            assert closed[0].m_is_ok()
            text = self.c_ReadAll(tmp_path / "logs")
            assert "wakes the writer" in text and "buffered until exit" in text
        except Exception:
            raise
        finally:
            release.set()
            if closer.ident is not None:
                closer.join(HANG_GUARD_S)
            monkeypatch.undo()
            RuntimeLog.s_Shutdown()

    def test_unhandled_thread_exception_logged_as_critical(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An exception escaping a worker thread is written as CRITICAL with its traceback."""
        try:

            def ignore_excepthook(_args: object) -> None:
                """Suppress default stderr traceback printing during the test."""
                return None

            monkeypatch.setattr(threading, "excepthook", ignore_excepthook)
            RuntimeLog.s_Configure(False, tmp_path / "logs", flush_interval_s=300.0)
            assert RuntimeLog.s_Start()

            def boom() -> None:
                """Raise a RuntimeError to trigger the thread excepthook."""
                raise RuntimeError("worker exploded")

            worker = threading.Thread(target=boom, name="doomed-worker")
            worker.start()
            worker.join(2.0)
            RuntimeLog.s_Flush()
            text = self.c_ReadAll(tmp_path / "logs")
            assert "CRITICAL" in text
            assert "RuntimeError: worker exploded" in text
            assert "doomed-worker" in text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_unhandled_exception_names_the_place_that_raised(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Not the audio thread: the hooks take the last frame of the traceback."""

        def break_the_worker() -> bool:
            """Raise, as a thread with a defect does."""
            try:
                raise ValueError("worker broke")
            finally:
                pass

        try:
            monkeypatch.setattr(sys, "excepthook", lambda *_error: True)
            RuntimeLog.s_Configure(False, tmp_path / "logs", flush_interval_s=300.0)
            assert RuntimeLog.s_Start()
            try:
                break_the_worker()
            except ValueError as exc:
                sys.excepthook(type(exc), exc, exc.__traceback__)
            path = RuntimeLog.s_GetLogPath()
            assert path is not None
            header = next(
                line
                for line in path.read_text(encoding="utf-8").splitlines()
                if "Unhandled exception" in line
            )
            assert "break_the_worker" in header
            assert RuntimeLog.LOCATION_DEFERRED not in header
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_a_main_thread_error_is_written_at_once_and_passed_on(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No flush needed; the earlier hooks run, and s_Shutdown puts both of them back."""
        passed_on: list[BaseException] = []

        def previous_hook(_type: object, error: BaseException, _trace: object) -> None:
            """Take the error silently, as the hook that was there before."""
            passed_on.append(error)

        def previous_thread_hook(_args: object) -> None:
            """Stay silent."""
            return None

        try:
            monkeypatch.setattr(sys, "excepthook", previous_hook)
            monkeypatch.setattr(threading, "excepthook", previous_thread_hook)
            RuntimeLog.s_Configure(False, tmp_path / "logs", flush_interval_s=300.0)
            assert RuntimeLog.s_Start()
            assert sys.excepthook is not previous_hook
            try:
                raise ValueError("main thread broke")
            except ValueError as exc:
                sys.excepthook(type(exc), exc, exc.__traceback__)
                assert passed_on == [exc]
            text = self.c_ReadAll(tmp_path / "logs")
            assert "CRITICAL" in text and "Unhandled exception in main thread" in text
            assert "Traceback" in text and "ValueError: main thread broke" in text
            RuntimeLog.s_Shutdown()
            assert sys.excepthook is previous_hook
            assert threading.excepthook is previous_thread_hook
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_a_failed_write_is_reported_and_the_entry_kept(self, tmp_path: Path) -> None:
        """While the log folder cannot be made the flush is an error; later the entry is there."""
        try:
            blocker = tmp_path / "blocker"
            blocker.write_text("x", encoding="utf-8")
            RuntimeLog.s_Configure(False, blocker / "logs", flush_interval_s=300.0)
            assert RuntimeLog.s_Error("kept for later")
            assert RuntimeLog.s_Flush().m_is_err()
            blocker.unlink()
            assert RuntimeLog.s_Flush().m_is_ok()
            assert RuntimeLog.s_Flush().m_is_ok()
            headers = [
                line
                for line in self.c_ReadAll(blocker / "logs").splitlines()
                if line.endswith("kept for later")
            ]
            assert len(headers) == 1
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_lost_entries_are_counted_in_the_log(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Whoever reads the log later must know that something is missing."""
        try:
            monkeypatch.setattr(runtime_log, "RuntimeLogBuffer", partial(RuntimeLogBuffer, 1))
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            assert RuntimeLog.s_Info("fits") and not RuntimeLog.s_Info("does not fit")
            assert RuntimeLog.s_Flush().m_is_ok() and RuntimeLog.s_Flush().m_is_ok()
            assert "dropped=1" in self.c_ReadAll(tmp_path / "logs")
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_unconfigured_log_keeps_nothing_and_clean_run_creates_no_file(
        self, tmp_path: Path
    ) -> None:
        """Before s_Configure every call returns False; a configured clean run writes no file."""
        try:
            RuntimeLog.s_Shutdown()
            assert not RuntimeLog.s_Error("nobody listens")
            RuntimeLog.s_Configure(False, tmp_path / "logs", flush_interval_s=300.0)
            assert RuntimeLog.s_Start()
            RuntimeLog.s_Info("filtered out")
            RuntimeLog.s_Shutdown()
            assert not (tmp_path / "logs").exists()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_fields_named_like_parameters_do_not_collide(self, tmp_path: Path) -> None:
        """message, category and exc-free names such as 'message' are accepted as fields."""
        try:
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            assert RuntimeLog.s_Info("first", RuntimeEventCategory.API, message="m", category="c")
            assert RuntimeLog.s_Warning("second", message="w")
            assert RuntimeLog.s_Error("third", category="e")
            RuntimeLog.s_Flush()
            text = self.c_ReadAll(tmp_path / "logs")
            assert "first" in text and "message='m'" in text and "category='c'" in text
            assert "second" in text and "message='w'" in text
            assert "third" in text and "category='e'" in text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
