"""One of the six networks at a glance."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class ModelCard:
    """Name and best result above, what it does now and its goal below; a click opens it."""

    HEIGHT: int = 74

    def __init__(self, parent: Any, title: str, on_click: Callable[[], Any]) -> None:
        """Build the card; it is updated in place."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.m_frame: Any = ui.CTkFrame(
                parent, height=self.HEIGHT, corner_radius=10, border_width=1, fg_color=T.PANEL,
                border_color=T.BORDER,
            )
            self.m_frame.grid_propagate(False)
            self.m_frame.grid_columnconfigure(0, weight=1)

            def Label(size: int, colour: str, bold: bool = False) -> Any:
                """Return an empty label."""
                return ui.CTkLabel(self.m_frame, text="", font=T.s_Font(size, bold),
                                   text_color=colour, height=16, anchor="w")

            name, self.__m_value = Label(13, T.TEXT, True), Label(15, T.TEXT, True)
            name.configure(text=title)
            self.__m_now, self.__m_goal = Label(11, T.MUTED), Label(11, T.MUTED)
            name.grid(row=0, column=0, sticky="w", padx=(12, 4), pady=(8, 0))
            self.__m_value.grid(row=0, column=1, sticky="e", padx=(4, 12), pady=(8, 0))
            self.__m_now.grid(row=1, column=0, columnspan=2, sticky="w", padx=12)
            self.__m_goal.grid(row=2, column=0, columnspan=2, sticky="w", padx=12)
            for widget in (self.m_frame, name, self.__m_value, self.__m_now, self.__m_goal):
                widget.bind("<Button-1>", lambda _: on_click())
                widget.configure(cursor="hand2")
            self.__m_shown: Any = None
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ModelCard: {exc}") from exc
        finally:
            pass

    def m_show(self, value: str, now: tuple[str, str], goal: str, picked: bool) -> bool:
        """Show the best result, (words, colour) for what it does, and its goal."""
        try:
            if (value, now, goal, picked) == self.__m_shown:
                return True
            self.__m_shown = (value, now, goal, picked)
            self.__m_value.configure(text=value)
            self.__m_now.configure(text=now[0], text_color=now[1])
            self.__m_goal.configure(text=goal)
            self.m_frame.configure(border_color=T.ACCENT if picked else T.BORDER,
                                   fg_color=T.RAISED if picked else T.PANEL)
            return True
        except Exception:
            return False
        finally:
            pass
