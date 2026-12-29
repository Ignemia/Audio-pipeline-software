"""Game-start warning: once per game, only for a demanding model, and its three buttons."""

import pytest

from src.app import (
    GameSessionState,
    GameWarningAction,
    GameWarningPolicy,
    GameWarningService,
    RunningGameDetector,
)
from src.diagnostics import RuntimeLog
from tests.support.fake_game_warning_window import FakeGameWarningWindow


class TestGameWarning:
    """A scripted game, a fake window, recorded actions."""

    def setup_method(self) -> bool:
        """Start without a game, with a demanding model loaded and warnings on."""
        try:
            self.m_game: bool = False
            self.m_demanding: bool = True
            self.m_enabled: bool = True
            self.m_calls: list[str] = []
            self.m_window: FakeGameWarningWindow = FakeGameWarningWindow()
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Broken() -> bool:
        """Fail like a refused Windows call."""
        try:
            raise OSError("access denied")
        except Exception:
            raise
        finally:
            pass

    def m_disable(self) -> bool:
        """Store "Don't warn me again"."""
        try:
            self.m_enabled = False
            self.m_calls.append("disable")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_use_smaller(self) -> bool:
        """Record the switch to the smaller model."""
        try:
            self.m_calls.append("smaller")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_make_service(self, can_restart: bool = True) -> GameWarningService:
        """Build the coordinator around the scripted parts."""
        try:
            return GameWarningService(
                detector=RunningGameDetector(probe=lambda: self.m_game),
                policy=GameWarningPolicy(),
                window=self.m_window,
                is_demanding=lambda: self.m_demanding,
                is_warning_enabled=lambda: self.m_enabled,
                disable_warning=self.m_disable,
                use_smaller_model=self.m_use_smaller,
                can_restart=can_restart,
            )
        except Exception:
            raise
        finally:
            pass

    def test_detector_reports_a_start_once(self) -> None:
        """NONE, STARTED once, RUNNING, NONE, and STARTED again for the next game."""
        try:
            detector = RunningGameDetector(probe=lambda: self.m_game)
            seen = []
            for game in (False, True, True, True, False, True):
                self.m_game = game
                seen.append(detector.m_poll())
            assert seen == [
                GameSessionState.NONE,
                GameSessionState.STARTED,
                GameSessionState.RUNNING,
                GameSessionState.RUNNING,
                GameSessionState.NONE,
                GameSessionState.STARTED,
            ]
        except Exception:
            raise
        finally:
            pass

    def test_broken_probe_means_no_game(self) -> None:
        """A failing Windows call neither raises nor warns."""
        try:
            detector = RunningGameDetector(probe=self.c_Broken)
            assert detector.m_poll() == GameSessionState.NONE
        except Exception:
            raise
        finally:
            pass

    def test_warns_once_per_game_for_demanding_models(self) -> None:
        """One warning per game for a demanding model, none otherwise or when off."""
        try:
            for demanding, enabled, expected in (
                (True, True, 2),
                (False, True, 0),
                (True, False, 0),
            ):
                self.m_window = FakeGameWarningWindow()
                self.m_demanding = demanding
                self.m_enabled = enabled
                self.m_game = False
                service = self.m_make_service()
                for game in (False, True, True, True, False, False, True, True):
                    self.m_game = game
                    service.m_tick()
                assert self.m_window.m_shown_count == expected
        except Exception:
            raise
        finally:
            pass

    def test_window_closes_with_the_game(self) -> None:
        """Nobody has to dismiss a warning about a game that has ended."""
        try:
            service = self.m_make_service()
            self.m_game = True
            service.m_tick()
            assert self.m_window.m_is_open
            self.m_game = False
            service.m_tick()
            assert not self.m_window.m_is_open
        except Exception:
            raise
        finally:
            pass

    def test_a_window_that_cannot_open_is_reported_and_tried_again_next_game(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No window and no action; the same game is not retried, the next one warns again."""
        try:
            logged: list[str] = []
            monkeypatch.setattr(
                RuntimeLog, "s_Error", lambda message, *_args, **_fields: logged.append(message)
            )
            self.m_window = FakeGameWarningWindow(open_fails=True)
            service = self.m_make_service()
            self.m_game = True
            assert not service.m_tick()
            assert not service.m_tick()
            assert not self.m_window.m_is_open and self.m_window.m_shown_count == 1
            assert logged == ["no window"]
            self.m_game = False
            service.m_tick()
            self.m_window.m_open_fails = False
            self.m_game = True
            assert service.m_tick()
            assert self.m_window.m_is_open and self.m_calls == []
        except Exception:
            raise
        finally:
            pass

    def test_warning_actions(self) -> None:
        """Dismiss only closes; the others also act, exactly once; no action runs by itself."""
        try:
            for button, expected in (
                (GameWarningAction.DISMISS, []),
                (GameWarningAction.NEVER_AGAIN, ["disable"]),
                (GameWarningAction.SMALLER_MODEL, ["smaller"]),
            ):
                self.setup_method()
                service = self.m_make_service()
                self.m_game = True
                service.m_tick()
                assert self.m_calls == []
                assert self.m_window.m_press(button)
                assert not self.m_window.m_is_open and self.m_calls == expected
                service.m_tick()
                assert self.m_window.m_shown_count == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_second_press_and_a_late_press_do_nothing(self) -> None:
        """A click and a hotkey together act once; a press as the game ends does not act."""
        try:
            service = self.m_make_service()
            self.m_game = True
            service.m_tick()
            press = self.m_window.m_on_action
            assert press is not None
            assert press(GameWarningAction.SMALLER_MODEL)
            assert not press(GameWarningAction.SMALLER_MODEL)
            assert self.m_calls == ["smaller"]

            self.m_game = False
            service.m_tick()
            self.m_game = True
            service.m_tick()
            press = self.m_window.m_on_action
            assert press is not None and self.m_window.m_shown_count == 2
            self.m_game = False
            service.m_tick()
            assert not press(GameWarningAction.NEVER_AGAIN)
            assert self.m_calls == ["smaller"]
        except Exception:
            raise
        finally:
            pass

    def test_the_smaller_model_is_offered_only_when_the_app_can_restart(self) -> None:
        """With --no-persist the button would close the warning and change nothing."""
        try:
            for can_restart in (True, False):
                self.m_window = FakeGameWarningWindow()
                self.m_game = True
                self.m_make_service(can_restart).m_tick()
                offered = self.m_window.m_offered
                assert (GameWarningAction.SMALLER_MODEL in offered) is can_restart
                assert {GameWarningAction.DISMISS, GameWarningAction.NEVER_AGAIN} <= offered
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_action_is_logged(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The window closes all the same, so the log is the only sign."""
        try:
            logged: list[str] = []
            monkeypatch.setattr(
                RuntimeLog, "s_Error", lambda message, *_args, **_kwargs: logged.append(message)
            )
            monkeypatch.setattr(self, "m_use_smaller", lambda: False)
            service = self.m_make_service()
            self.m_game = True
            service.m_tick()
            assert not self.m_window.m_press(GameWarningAction.SMALLER_MODEL)
            assert logged == ["The game warning's action failed: smaller_model"]
        except Exception:
            raise
        finally:
            pass

