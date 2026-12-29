"""Unit tests for ApiActionLogger: refused requests, unreadable bodies and escaped errors."""

from pathlib import Path

from src.diagnostics import ApiActionLogger, RuntimeLog


class TestApiActionLogger:
    """The two log methods, read back from the written entries."""

    @staticmethod
    def c_Lines(logs: Path) -> list[str]:
        """Flush and return all log lines written so far."""
        try:
            RuntimeLog.s_Flush()
            files = sorted(logs.glob("run-*.log*"))
            return "".join(p.read_text(encoding="utf-8") for p in files).splitlines()
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_request_is_a_warning_with_the_reason(self, tmp_path: Path) -> None:
        """A 4xx answer is a WARNING that carries the request body and the answer's message."""
        try:
            RuntimeLog.s_Configure(True, tmp_path, flush_interval_s=300.0)
            assert ApiActionLogger.s_LogDispatch(
                "PUT",
                "/api/nodes/gate/?x=1",
                404,
                1.0,
                b'{"threshold_db": -30}',
                {"message": "No such node"},
            )
            [line] = self.c_Lines(tmp_path)
            assert "WARNING" in line and "PUT /api/nodes/gate 404 (1.0 ms)" in line
            assert "response_message='No such node'" in line
            assert "body={'threshold_db': -30}" in line
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_a_body_that_is_not_json_is_logged_as_text(self, tmp_path: Path) -> None:
        """The entry is written with the raw text of the body."""
        try:
            RuntimeLog.s_Configure(True, tmp_path, flush_interval_s=300.0)
            assert ApiActionLogger.s_LogDispatch(
                "POST", "/api/nodes", 400, 1.0, b"{broken", {"message": "Bad JSON"}
            )
            [line] = self.c_Lines(tmp_path)
            assert "body='{broken'" in line
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_a_server_error_without_dev_names_only_the_body_keys(self, tmp_path: Path) -> None:
        """Users attach these logs to reports: no device name or note goes into them."""
        try:
            RuntimeLog.s_Configure(False, tmp_path, flush_interval_s=300.0)
            body = b'{"note": "private words", "device": "Desk mic"}'
            assert ApiActionLogger.s_LogDispatch(
                "PUT", "/api/settings", 500, 1.0, body, {"message": "Disk full"}
            )
            text = "\n".join(self.c_Lines(tmp_path))
            assert "body_keys=['device', 'note']" in text
            assert "private words" not in text and "Desk mic" not in text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_an_escaped_error_is_written_with_its_traceback(self, tmp_path: Path) -> None:
        """s_LogFailure writes an ERROR with the traceback, also without --dev."""
        try:
            RuntimeLog.s_Configure(False, tmp_path, flush_interval_s=300.0)
            try:
                raise OSError("body cut off")
            except OSError as error:
                assert ApiActionLogger.s_LogFailure("POST", "/api/settings/?a=1", error)
            lines = self.c_Lines(tmp_path)
            assert "ERROR" in lines[0] and "POST /api/settings dispatch failed" in lines[0]
            assert any("OSError: body cut off" in line for line in lines[1:])
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
