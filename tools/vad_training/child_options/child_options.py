"""How a hand-made network enters the next generation."""

from typing import Any

from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class ChildOptions:
    """The defaults make it exactly one ordinary child."""

    EACH: str = "into each batch"
    TOTAL: str = "into the whole generation"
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
            self.__m_place: Any = ui.CTkOptionMenu(
                self.m_frame, values=[self.EACH, self.TOTAL], button_color=T.BORDER,
                button_hover_color=T.ACCENT, dropdown_fg_color=T.RAISED,
                dropdown_font=T.s_Font(12), **look,
            )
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
            def Title(text: str, row: int, wide: bool = False) -> bool:
                """Put a caption in front of or above a field."""
                ui.CTkLabel(
                    self.m_frame, text=text, font=T.s_Font(12), text_color=T.MUTED, anchor="w"
                ).grid(row=row, column=0, columnspan=2 if wide else 1, sticky="w", pady=2)
                return True

            Title("At the start of the next generation, place", 0, True)
            pair = ui.CTkFrame(self.m_frame, fg_color="transparent")
            pair.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 4))
            pair.grid_columnconfigure(1, weight=1)
            self.__m_copies.grid(in_=pair, row=0, column=0, padx=(0, 6))
            self.__m_place.grid(in_=pair, row=0, column=1, sticky="ew")
            self.__m_copies.lift()
            self.__m_place.lift()
            self.__m_vary.grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 4))
            Title("Protect for generations", 3)
            self.__m_keep.grid(row=3, column=1, sticky="e", pady=2)
            Title("Each copy takes the place of a", 4, True)
            self.__m_replace.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(2, 0))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ChildOptions: {exc}") from exc
        finally:
            pass

    def m_request(
        self, genome: Any, parent_id: int, population: int, batches: int = 1
    ) -> ManualChildRequest:
        """Return the request for the trainer; raises ValueError with a readable reason."""
        try:
            copies, keep = self.__m_copies.get().strip(), self.__m_keep.get().strip()
            each = self.__m_place.get() == self.EACH
            most = max(1, population // 10 // (batches if each else 1))
            if not copies.isdigit() or not 1 <= int(copies) <= most:
                raise ValueError(f"Copies must be a number from 1 to {most}")
            if not keep.isdigit() or int(keep) > 1000:
                raise ValueError("Protection must be a number from 0 to 1000")
            lowest = self.__m_replace.get() == self.LOWEST
            return ManualChildRequest(
                genome, parent_id, int(copies), bool(self.__m_vary.get()), int(keep),
                ManualChildRequest.REPLACE_LOWEST if lowest
                else ManualChildRequest.REPLACE_RANDOM,
                per_batch=each,
            )
        except ValueError:
            raise
        finally:
            pass
