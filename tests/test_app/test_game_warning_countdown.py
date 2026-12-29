"""The warning's countdown and its failures, without opening a window."""

import ctypes
import sys
from unittest.mock import MagicMock

import pytest

from src.app import (
    GameWarningAction,
    GameWarningConstants,
    GameWarningMessageHandler,
    GameWarningWindow,
)
from src.diagnostics import RuntimeLog
from src.win32 import WindowMessage


class TestGameWarningCountdown:
    """The message handler against stand-ins for user32 and the painter."""

    def test_countdown_dismisses_when_the_buttons_are_in_another_order(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A countdown that pressed the first button would switch the model by itself."""
        try:
            turned = tuple(reversed(GameWarningConstants.BUTTONS))
            monkeypatch.setattr(GameWarningConstants, "BUTTONS", turned)
            handler = GameWarningMessageHandler(MagicMock(), 1, MagicMock(), 0.0)
            handler.m_refresh()
            assert handler.m_get_choice() == GameWarningAction.DISMISS
        except Exception:
            raise
        finally:
            pass

    @pytest.fixture(name="logged")
    def m_record_log(self, monkeypatch: pytest.MonkeyPatch) -> list[str]:
        """Keep the errors that would go to the log."""
        try:
            lines: list[str] = []
            monkeypatch.setattr(
                RuntimeLog,
                "s_Error",
                lambda message, *_args, exc=None, **_fields: lines.append(f"{message} {exc}"),
            )
            return lines
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_drawn", [True, False])
    def test_a_warning_that_cannot_be_drawn_is_closed_and_logged(
        self, logged: list[str], is_drawn: bool
    ) -> None:
        """An empty window over the game for 30 s would only be in the way."""
        try:
            user, painter = MagicMock(), MagicMock()
            user.BeginPaint.return_value = 5
            painter.m_paint.return_value = is_drawn
            handler = GameWarningMessageHandler(user, 1, painter, 30.0)
            assert handler.m_handle(1, WindowMessage.PAINT, 0, 0) == 0
            assert user.EndPaint.call_count == 1
            assert user.DestroyWindow.call_count == len(logged) == int(not is_drawn)
            assert handler.m_get_choice() is None
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_window_leaves_its_reason_in_the_log(
        self, logged: list[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The reason is known only on the window's own thread."""
        try:
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(
                ctypes, "WinDLL", MagicMock(side_effect=OSError("no user32")), raising=False
            )
            assert GameWarningWindow().m_show(lambda _action: True).m_is_err()
            assert len(logged) == 1 and "no user32" in logged[0]
        except Exception:
            raise
        finally:
            pass
