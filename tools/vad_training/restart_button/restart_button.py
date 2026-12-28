"""The button that starts one network over."""

import time
from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class RestartButton:
    """Says whose networks go, asks once more, and tells below what happens."""

    SURE_MS: int = 8000  # to press again
    LONG_SECONDS: float = 60.0  # a training is ended within a few
    WAITS: str = "{} is ended and starts over in a moment."
    LONG: str = ("{} still waits. If the training began before the program was updated, press "
                 "Stop training, then Go on.")
    DONE: str = "{} is put away. It begins with a new network."
    LATER: str = "{} is put away. It begins with a new network once you press Go on."

    def __init__(self, parent: Any, special: SpecialistRound, on_done: Callable[[], Any]) -> None:
        """Build it; the owner places m_frame."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_special: SpecialistRound = special
            self.__m_on_done: Callable[[], Any] = on_done
            self.__m_column: str = ""
            self.__m_doubt: str = ""
            self.__m_waiting: str = ""  # names that were asked for
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_text: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.MUTED, anchor="w",
                justify="left", wraplength=256)
            self.m_text.grid(row=0, column=0, sticky="ew", padx=2, pady=(0, 6))
            self.m_button: Any = ui.CTkButton(
                self.m_frame, text="", command=self.m_press, height=30, corner_radius=8,
                font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER)
            self.m_button.grid(row=1, column=0, sticky="ew")
            self.m_text.grid_remove()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize RestartButton: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Title(column: str) -> str:
        """Return the name of a network."""
        try:
            return TrainingProgram.TITLES[TrainingProgram.COLUMNS.index(column)]
        except Exception:
            raise
        finally:
            pass

    def m_show(self, column: str) -> bool:
        """Follow the network that is shown, and what became of the last press."""
        try:
            if column != self.__m_column:
                self.__m_column = column
                self.__m_calm()
                if not self.__m_waiting:
                    self.__m_say("")
            restart, busy = self.__m_special.m_restart, self.__m_special.m_is_active()
            asked = restart.m_asked()
            if asked and not busy and restart.m_finish(self.__m_special.m_folder()):
                asked = {}
            if asked:
                self.__m_waiting = ", ".join(self.s_Title(name) for name in asked)
                late = time.time() - min(asked.values()) > self.LONG_SECONDS
                self.__m_say((self.LONG if late else self.WAITS).format(self.__m_waiting))
            elif self.__m_waiting:
                self.__m_say((self.DONE if busy else self.LATER).format(self.__m_waiting))
                self.__m_waiting = ""
            possible = column not in asked and restart.m_is_possible(column)
            (self.m_button.grid if possible else self.m_button.grid_remove)()
            return possible
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_press(self) -> bool:
        """Ask once more, then ask for it; True when it was asked for."""
        try:
            title, special = self.s_Title(self.__m_column), self.__m_special
            if not self.__m_doubt:
                made = [self.s_Title(name) for name in special.m_restart.s_Made(
                    special.m_folder(), self.__m_column)]
                more = f" {' and '.join(made)} contain it and go along." if made else ""
                self.m_button.configure(
                    text=f"Really start {title} over?", fg_color=T.DANGER, hover_color=T.WARNING)
                self.__m_say(f"Press again: all networks of {title} go to the legacy models and "
                             f"it trains again from nothing.{more} All others stay.")
                self.__m_doubt = self.m_frame.after(self.SURE_MS, self.__m_hesitated)
                return False
            self.__m_calm()
            special.m_restart.m_ask(self.__m_column)
            self.__m_waiting = title
            self.m_show(self.__m_column)
            self.__m_on_done()
            return True
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.__m_say(f"It was not started over: {exc}")
            return False
        finally:
            pass

    def __m_hesitated(self) -> bool:
        """The second press did not come."""
        try:
            self.__m_say("")
            return self.__m_calm()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_calm(self) -> bool:
        """Forget the first press."""
        try:
            if self.__m_doubt:
                self.m_frame.after_cancel(self.__m_doubt)
            self.__m_doubt = ""
            self.m_button.configure(text=f"Start {self.s_Title(self.__m_column)} over",
                                    fg_color=T.RAISED, hover_color=T.BORDER)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_say(self, text: str) -> bool:
        """Show a text above the button; none takes no place."""
        try:
            self.m_text.configure(text=text)
            (self.m_text.grid if text else self.m_text.grid_remove)()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
