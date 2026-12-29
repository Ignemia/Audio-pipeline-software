"""The warning's countdown dismisses, whatever the order of its buttons; no window is opened."""

from unittest.mock import MagicMock

import pytest

from src.app import GameWarningAction, GameWarningConstants, GameWarningMessageHandler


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
