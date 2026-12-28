"""Unit tests for the static RuntimeLog facade (severity filter, sync, shutdown, hooks)."""

import re
import threading
import time
from pathlib import Path

from src.diagnostics import RuntimeEventCategory, RuntimeLog, RuntimeLogSeverity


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
            assert RuntimeLog.s_IsEnabled(RuntimeLogSeverity.INFO)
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
            t0 = time.perf_counter()
            assert RuntimeLog.s_Shutdown().m_is_ok()
            assert time.perf_counter() - t0 < 1.0
            assert "buffered until exit" in self.c_ReadAll(tmp_path / "logs")
            assert not RuntimeLog.s_Info("after shutdown")
            assert "RuntimeLogFlush" not in [t.name for t in threading.enumerate()]
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_unhandled_thread_exception_logged_as_critical(self, tmp_path: Path) -> None:
        """An exception escaping a worker thread is written as CRITICAL with its traceback."""
        try:
            saved_hook = threading.excepthook
            def ignore_excepthook(_args: object) -> None:
                """Suppress default stderr traceback printing during the test."""
                return None

            threading.excepthook = ignore_excepthook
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
            RuntimeLog.s_Shutdown()
            threading.excepthook = saved_hook
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_unhandled_exception_names_the_place_that_raised(self, tmp_path: Path) -> None:
        """Not the audio thread: the hooks take the last frame of the traceback."""

        def break_the_worker() -> bool:
            """Raise, as a thread with a defect does."""
            try:
                raise ValueError("worker broke")
            finally:
                pass

        try:
            RuntimeLog.s_Configure(False, tmp_path / "logs", flush_interval_s=300.0)
            try:
                break_the_worker()
            except ValueError as exc:
                assert RuntimeLog.c_ProcessHook(type(exc), exc, exc.__traceback__)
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
