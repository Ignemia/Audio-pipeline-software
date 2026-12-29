"""QUALITY-API-30: a failed or refused connection leaves a line in the runtime log."""

from pathlib import Path

import pytest

from src.api import HttpServerConstants, StaticAssetService
from src.diagnostics import RuntimeLog
from tests.test_api.test_http_connection_limits import TestHttpConnectionLimits


class TestHttpFailureLog:
    """What the page only sees as a network error is named in the log."""

    @staticmethod
    def s_Capture(monkeypatch: pytest.MonkeyPatch) -> list[str]:
        """The messages given to the runtime log."""
        messages: list[str] = []
        try:

            def keep(*entry: object) -> bool:
                """Stand in for RuntimeLog.s_Write."""
                messages.append(str(entry[1]))  # severity, message, ...
                return True

            monkeypatch.setattr(RuntimeLog, "s_Write", keep)
            return messages
        except Exception:
            raise
        finally:
            pass

    def test_a_static_answer_that_fails_is_logged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The asset lookup raises."""
        try:
            messages = self.s_Capture(monkeypatch)

            def fail(_service: StaticAssetService, path: str) -> Path:
                """Raise instead of looking up the asset."""
                raise RuntimeError(f"broken lookup of {path}")

            monkeypatch.setattr(StaticAssetService, "m_resolve_asset_path", fail)
            server, port = TestHttpConnectionLimits.s_Start(tmp_path)
            try:
                with TestHttpConnectionLimits.s_Connect(port) as client:
                    client.sendall(b"GET /x.js HTTP/1.1\r\nHost: a\r\n\r\n")
                    assert TestHttpConnectionLimits.s_ReadToEnd(client) == b""
            finally:
                server.m_stop()
            assert any("GET /x.js" in message for message in messages)
        except Exception:
            raise
        finally:
            pass

    def test_only_the_first_refused_connection_is_logged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No slot at all: two refusals, one line."""
        try:
            messages = self.s_Capture(monkeypatch)
            monkeypatch.setattr(HttpServerConstants, "MAX_OPEN_CONNECTIONS", 0)
            server, port = TestHttpConnectionLimits.s_Start(tmp_path)
            try:
                for _ in range(2):
                    with TestHttpConnectionLimits.s_Connect(port) as client:
                        assert TestHttpConnectionLimits.s_ReadToEnd(client) == b""
            finally:
                server.m_stop()
            assert messages.count(HttpServerConstants.MSG_CONNECTIONS_FULL) == 1
        except Exception:
            raise
        finally:
            pass
