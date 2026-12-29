"""Shows the game-start warning and carries out its buttons."""

import threading
from collections.abc import Callable

from src.app.enums import GameSessionState, GameWarningAction
from src.app.game_warning_policy import GameWarningPolicy
from src.app.i_game_warning_window import IGameWarningWindow
from src.app.running_game_detector import RunningGameDetector
from src.diagnostics import RuntimeEventCategory, RuntimeLog


class GameWarningService:
    """One warning per game; it closes with the game and never acts without a click."""

    def __init__(
        self,
        detector: RunningGameDetector,
        policy: GameWarningPolicy,
        window: IGameWarningWindow,
        is_demanding: Callable[[], bool],
        is_warning_enabled: Callable[[], bool],
        disable_warning: Callable[[], bool],
        use_smaller_model: Callable[[], bool],
        can_restart: bool = True,
    ) -> None:
        """Bind the parts; the callables read and change the app's settings.

        can_restart is False when the app cannot restart, so the smaller model is not offered.
        """
        try:
            self.__m_detector: RunningGameDetector = detector
            self.__m_policy: GameWarningPolicy = policy
            self.__m_window: IGameWarningWindow = window
            self.__m_is_demanding: Callable[[], bool] = is_demanding
            self.__m_is_warning_enabled: Callable[[], bool] = is_warning_enabled
            self.__m_actions: dict[GameWarningAction, Callable[[], bool]] = {
                GameWarningAction.NEVER_AGAIN: disable_warning,
                GameWarningAction.SMALLER_MODEL: use_smaller_model,
            }
            self.__m_offered: frozenset[GameWarningAction] = frozenset(GameWarningAction)
            if not can_restart:
                self.__m_offered -= {GameWarningAction.SMALLER_MODEL}
            self.__m_open: bool = False
            self.__m_lock: threading.Lock = threading.Lock()
        except Exception as exc:
            raise RuntimeError("Failed to initialize GameWarningService") from exc
        finally:
            pass

    def m_tick(self) -> bool:
        """Look for a game once; True when a warning opened."""
        try:
            state = self.__m_detector.m_poll()
            if state == GameSessionState.NONE:
                self.m_close()
                return False
            demanding, enabled = self.__m_is_demanding(), self.__m_is_warning_enabled()
            if not self.__m_policy.m_should_warn(state, demanding, enabled):
                return False
            with self.__m_lock:
                self.__m_open = True
            shown = self.__m_window.m_show(self.m_handle_action, self.__m_offered)
            if shown.m_is_err():
                RuntimeLog.s_Error(shown.m_get_message(), RuntimeEventCategory.LIFECYCLE)
            return shown.m_is_ok()
        except Exception as exc:
            RuntimeLog.s_Error(
                "The game warning failed", RuntimeEventCategory.LIFECYCLE, exc=exc
            )
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Close the window without an action; True when one was open."""
        try:
            with self.__m_lock:
                was_open = self.__m_open
                self.__m_open = False
            if was_open:
                self.__m_window.m_close()
            return was_open
        except Exception:
            return False
        finally:
            pass

    def m_handle_action(self, action: GameWarningAction) -> bool:
        """Close the window and carry out the button; a second press does nothing."""
        try:
            if not self.m_close():
                return False
            run = self.__m_actions.get(action)
            done = True if run is None else run()
            if not done:
                message = f"The game warning's action failed: {action.value}"
                RuntimeLog.s_Error(message, RuntimeEventCategory.SETTINGS)
            return done
        except Exception:
            return False
        finally:
            pass
