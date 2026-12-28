"""One of the six networks at a glance."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class ModelCard:
    """Name and points as a whole, small below them those in its stage, then what it does now and
    its goal; a click opens it.

    The button gives its training priority over the others; it is there while that makes sense.
    """

    HEIGHT: int = 108
    FIRST: str = "Prioritize"
    IS_FIRST: str = "Prioritized"

    def __init__(
        self, parent: Any, title: str, on_click: Callable[[], Any], on_first: Callable[[], Any]
    ) -> None:
        """Build the card; it is updated in place."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.m_frame: Any = ui.CTkFrame(
                parent, height=self.HEIGHT, corner_radius=10, border_width=1, fg_color=T.PANEL,
                border_color=T.BORDER,
            )
            self.m_frame.grid_propagate(False)
            self.m_frame.grid_columnconfigure(0, weight=1)
            head = ui.CTkFrame(self.m_frame, fg_color="transparent")
            head.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 0))
            head.grid_columnconfigure(0, weight=1)

            def Label(size: int, colour: str, bold: bool = False, place: Any = None) -> Any:
                """Return an empty label."""
                return ui.CTkLabel(place or self.m_frame, text="", font=T.s_Font(size, bold),
                                   text_color=colour, height=16, anchor="w")

            name, self.__m_value = (Label(size, T.TEXT, True, head) for size in (13, 18))
            name.configure(text=title)
            self.__m_stage: Any = Label(10, T.MUTED, False, head)
            self.__m_now, self.__m_goal = Label(11, T.MUTED), Label(11, T.MUTED)
            name.grid(row=0, column=0, sticky="w")
            self.__m_value.grid(row=0, column=1, sticky="e", padx=(4, 0))
            self.__m_stage.grid(row=1, column=0, columnspan=2, sticky="e")
            self.__m_now.grid(row=1, column=0, columnspan=2, sticky="w", padx=12)
            self.__m_goal.grid(row=2, column=0, sticky="w", padx=(12, 2))
            self.m_first: Any = ui.CTkButton(
                self.m_frame, text=self.FIRST, command=on_first, width=66, height=18,
                corner_radius=6, border_width=1, border_color=T.BORDER, font=T.s_Font(10),
            )
            self.__m_tested: Any = ui.CTkFrame(self.m_frame, fg_color="transparent")
            self.__m_tested.grid_columnconfigure(0, weight=1)
            self.__m_bar: Any = ui.CTkProgressBar(
                self.__m_tested, height=6, fg_color=T.BORDER, progress_color=T.ACCENT
            )
            self.__m_bar.grid(row=0, column=0, sticky="ew", padx=(0, 8))
            self.__m_count: Any = Label(10, T.MUTED, False, self.__m_tested)
            self.__m_count.grid(row=0, column=1, sticky="e")
            for widget in (self.m_frame, head, self.__m_count, name, self.__m_value, self.__m_stage,
                           self.__m_now, self.__m_goal):
                widget.bind("<Button-1>", lambda _: on_click())
                widget.configure(cursor="hand2")
            self.__m_shown: Any = None
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ModelCard: {exc}") from exc
        finally:
            pass

    def m_show(self, value: str, stage: str, now: tuple[str, str], goal: str, picked: bool,
               first: bool | None = None, tested: tuple[int, int] | None = None) -> bool:
        """Show both ratings of its best network, (words, colour) for what it does, and its goal.

        first says whether it has priority; None: there is nothing to give priority to. tested is
        how many networks of the present generation are tested, and how many it has.
        """
        try:
            if (value, stage, now, goal, picked, first, tested) == self.__m_shown:
                return True
            self.__m_shown = (value, stage, now, goal, picked, first, tested)
            if tested is None:
                self.__m_tested.grid_remove()
            else:
                self.__m_tested.grid(row=3, column=0, columnspan=2, sticky="ew", padx=12,
                                     pady=(3, 0))
                self.__m_bar.set(tested[0] / max(1, tested[1]))
                self.__m_count.configure(text=f"{tested[0]:,} / {tested[1]:,} networks")
            if first is None:
                self.m_first.grid_remove()
            else:
                self.m_first.grid(row=2, column=1, sticky="e", padx=(0, 10))
                self.m_first.configure(
                    text=self.IS_FIRST if first else self.FIRST,
                    fg_color=T.ACCENT if first else T.RAISED,
                    hover_color=T.ACCENT_LIGHT if first else T.BORDER,
                    text_color=T.TEXT if first else T.MUTED,
                )
            self.__m_value.configure(text=value)
            self.__m_stage.configure(text=stage)
            self.__m_now.configure(text=now[0], text_color=now[1])
            self.__m_goal.configure(text=goal)
            self.m_frame.configure(border_color=T.ACCENT if picked else T.BORDER,
                                   fg_color=T.RAISED if picked else T.PANEL)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
