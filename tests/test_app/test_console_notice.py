"""ConsoleNotice: every console line of the app also reaches the runtime log."""

import io
import sys

import pytest

from src.app import ConsoleNotice
from src.diagnostics import RuntimeLog


class TestConsoleNotice:
    """The three kinds of line against a recorded log."""

    def test_each_line_is_printed_and_logged_at_its_level(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A hidden server must not lose what it only showed on the console."""
        try:
            logged: list[tuple[str, str]] = []
            for level in ("s_Info", "s_Warning", "s_Error"):
                monkeypatch.setattr(
                    RuntimeLog,
                    level,
                    lambda text, *_args, name=level: logged.append((name, text)) is None,
                )
            assert ConsoleNotice.s_Info("started")
            assert ConsoleNotice.s_Warning("settings were odd")
            assert ConsoleNotice.s_Problem("no microphone")
            assert logged == [
                ("s_Info", "started"),
                ("s_Warning", "settings were odd"),
                ("s_Error", "no microphone"),
            ]
            console = capsys.readouterr()
            assert "started" in console.out
            assert "settings were odd" in console.err and "no microphone" in console.err
        except Exception:
            raise
        finally:
            pass

    def test_a_letter_the_console_cannot_show_loses_neither_line(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Output sent to a file uses the system code page, which lacks many letters."""
        try:
            logged: list[str] = []
            monkeypatch.setattr(
                RuntimeLog, "s_Info", lambda text, *_args: logged.append(text) is None
            )
            written = io.BytesIO()
            monkeypatch.setattr("sys.stdout", io.TextIOWrapper(written, encoding="cp1252"))

            assert ConsoleNotice.s_Info("settings of Łukasz")
            sys.stdout.flush()

            assert logged == ["settings of Łukasz"]
            assert b"settings of ?ukasz" in written.getvalue()
        except Exception:
            raise
        finally:
            pass
