"""How a hand-made network enters the next generation."""

from typing import Any

from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class ChildOptions:
    """The defaults make it exactly one ordinary child."""

    LOWEST: str = "Child of the weakest parents"
    RANDOM: str = "Random child"

    def __init__(self, parent: Any) -> None:
        """Build the option fields."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            look = {"height": 28, "font": T.s_Font(12), "fg_color": T.RAISED}
            field = {**look, "width": 60, "justify": "right", "border_color": T.BORDER}
            self.__m_copies: Any = ui.CTkEntry(self.m_frame, **field)
            self.__m_keep: Any = ui.CTkEntry(self.m_frame, **field)
            self.__m_copies.insert(0, "1")
            self.__m_keep.insert(0, "0")
            self.__m_vary: Any = ui.CTkSwitch(
                self.m_frame, text="Vary the extra copies slightly", font=T.s_Font(12),
                text_color=T.MUTED, progress_color=T.ACCENT, switch_height=16, switch_width=32,
            )
            self.__m_vary.select()
            self.__m_replace: Any = ui.CTkOptionMenu(
                self.m_frame, values=[self.LOWEST, self.RANDOM], button_color=T.BORDER,
                button_hover_color=T.ACCENT, dropdown_fg_color=T.RAISED,
                dropdown_font=T.s_Font(12), **look,
            )
            for row, (title, widget) in enumerate(
                (("Copies", self.__m_copies), ("Protect for generations", self.__m_keep))
            ):
                ui.CTkLabel(
                    self.m_frame, text=title, font=T.s_Font(12), text_color=T.MUTED, anchor="w"
                ).grid(row=row, column=0, sticky="w", pady=2)
                widget.grid(row=row, column=1, sticky="e", pady=2)
            self.__m_vary.grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 6))
            ui.CTkLabel(
                self.m_frame, text="It takes the place of a", font=T.s_Font(12),
                text_color=T.MUTED, anchor="w",
            ).grid(row=3, column=0, columnspan=2, sticky="w")
            self.__m_replace.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(2, 0))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ChildOptions: {exc}") from exc
        finally:
            pass

    def m_request(self, genome: Any, parent_id: int, population: int) -> ManualChildRequest:
        """Return the request for the trainer; raises ValueError with a readable reason."""
        try:
            copies, keep = self.__m_copies.get().strip(), self.__m_keep.get().strip()
            if not copies.isdigit() or not 1 <= int(copies) <= population // 10:
                raise ValueError(f"Copies must be a number from 1 to {population // 10}")
            if not keep.isdigit() or int(keep) > 1000:
                raise ValueError("Protection must be a number from 0 to 1000")
            lowest = self.__m_replace.get() == self.LOWEST
            return ManualChildRequest(
                genome, parent_id, int(copies), bool(self.__m_vary.get()), int(keep),
                ManualChildRequest.REPLACE_LOWEST if lowest
                else ManualChildRequest.REPLACE_RANDOM,
            )
        except ValueError:
            raise
        finally:
            pass
