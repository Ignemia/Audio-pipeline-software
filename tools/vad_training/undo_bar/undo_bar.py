"""The buttons that take a change back and do it again."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.change_history import ChangeHistory
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.settings_state import SettingsState
from tools.vad_training.torch_module_host import TorchModuleHost


class UndoBar:
    """Looks for a change whenever the mouse or a key was released or a field was left.

    Ctrl+Z and Ctrl+Y, or Ctrl+Shift+Z, do the same as the buttons.
    """

    SIGNS: tuple[tuple[str, bool], ...] = (("\u21b6", True), ("\u21b7", False))
    FONT: str = "Segoe UI Symbol"
    EVENTS: tuple[str, ...] = ("<ButtonRelease>", "<KeyRelease>", "<FocusOut>")
    KEYS: tuple[tuple[str, bool], ...] = (
        ("<Control-z>", True), ("<Control-y>", False), ("<Control-Shift-Z>", False),
        ("<Control-Shift-z>", False),
    )

    def __init__(
        self, parent: Any, window: Any, state: SettingsState, on_message: Callable[[str], Any],
        on_evaluation: Callable[[], Any],
    ) -> None:
        """Build both buttons; on_evaluation is called when the evaluation was put back."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_window: Any = window
            self.__m_state: SettingsState = state
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_on_evaluation: Callable[[], Any] = on_evaluation
            self.__m_waits: bool = False  # a look is planned
            self.m_history: ChangeHistory = ChangeHistory(state.m_take())
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_buttons: dict[bool, Any] = {}
            for place, (sign, back) in enumerate(self.SIGNS):
                button = ui.CTkButton(
                    self.m_frame, text=sign, command=lambda back=back: self.m_go(back), width=34,
                    height=34, corner_radius=8, font=(self.FONT, 16), fg_color=T.RAISED,
                    hover_color=T.BORDER, text_color=T.TEXT, text_color_disabled=T.DIM,
                )
                button.grid(row=0, column=place, padx=(0, 6))
                self.m_buttons[back] = button
            for event in self.EVENTS:
                window.bind(event, lambda _: self.__m_plan(), add="+")
            for keys, back in self.KEYS:
                window.bind(keys, lambda _, back=back: self.m_go(back), add="+")
            self.__m_show()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize UndoBar: {exc}") from exc
        finally:
            pass

    def __m_show(self) -> bool:
        """A button without a step is grey."""
        try:
            for back, button in self.m_buttons.items():
                wanted = "normal" if self.m_history.m_count(back) else "disabled"
                if button.cget("state") != wanted:
                    button.configure(state=wanted)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_plan(self) -> bool:
        """Look as soon as the widgets have handled the event."""
        try:
            if self.__m_waits:
                return False
            self.__m_waits = True
            self.__m_window.after_idle(self.m_look)
            return True
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.__m_waits = False
            return False
        finally:
            pass

    def m_look(self, pause: bool = False) -> bool:
        """Remember a change of the user; pause says that its switch was used just now."""
        try:
            self.__m_waits = False
            others = () if pause else (SettingsState.PAUSE,)
            found = self.m_history.m_look(self.__m_state.m_take(), others)
            self.__m_show()
            return found
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_go(self, back: bool) -> bool:
        """Take the newest change back, or do it again."""
        try:
            self.__m_window.focus_set()  # a number that is still being typed counts first
            self.__m_window.update()
            self.m_look()
            values = self.m_history.m_next(back)
            if not values:
                self.__m_on_message("There is nothing to undo." if back else
                                    "There is nothing to redo.")
                return False
            words = SettingsState.s_Words(values)
            problem = self.__m_state.m_put(values)
            self.m_history.m_move(back, self.__m_state.m_take(), not problem)
            self.__m_show()
            if not problem and set(values) & set(SettingsState.EVALUATION):
                self.__m_on_evaluation()
            if problem:
                words = f"{words} cannot be changed back. {problem}"
                self.__m_on_message(words[0].upper() + words[1:])
            else:
                self.__m_on_message(f"{'Undone' if back else 'Done again'}: {words}.")
            return not problem
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.__m_on_message(f"This did not work: {exc}")
            return False
        finally:
            pass
