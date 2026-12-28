"""One line with a design: its shape, its connections, and a button to remove it."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.population_design import PopulationDesign
from tools.vad_training.torch_module_host import TorchModuleHost


class DesignRow:
    """A typed value counts after Return or when the field is left; a refused one is put back."""

    def __init__(
        self, parent: Any, title: str, design: PopulationDesign,
        on_change: Callable[[str, str], bool], on_remove: Callable[[], Any],
    ) -> None:
        """Build it; on_change gets "layers" or "links" with the text, False: it is refused."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_change: Callable[[str, str], bool] = on_change
            self.__m_shown: dict[str, str] = {}
            self.m_fields: dict[str, Any] = {}
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(1, weight=1)
            ui.CTkLabel(self.m_frame, text=title, font=T.s_Font(12), text_color=T.MUTED, width=24,
                        anchor="w").grid(row=0, column=0, padx=(0, 6))
            for place, (name, wide) in enumerate((("layers", 190), ("links", 72)), 1):
                entry = ui.CTkEntry(
                    self.m_frame, width=wide, height=28, font=T.s_Font(12), fg_color=T.RAISED,
                    border_color=T.BORDER, justify="center")
                for event in ("<Return>", "<FocusOut>"):
                    entry.bind(event, lambda _, name=name: self.m_set(
                        name, self.m_fields[name].get()))
                entry.grid(row=0, column=place, padx=(0, 8), sticky="ew" if place == 1 else "")
                self.m_fields[name] = entry
            self.m_remove: Any = ui.CTkButton(
                self.m_frame, text="Remove", command=on_remove, width=64, height=28,
                font=T.s_Font(11), fg_color=T.RAISED, hover_color=T.DANGER, text_color=T.MUTED)
            self.m_remove.grid(row=0, column=3)
            self.m_show(design)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DesignRow: {exc}") from exc
        finally:
            pass

    def m_show(self, design: PopulationDesign) -> bool:
        """Put the values of a design into the fields."""
        try:
            self.__m_shown = {"layers": design.m_name(), "links": str(design.m_links)}
            for name, text in self.__m_shown.items():
                self.m_fields[name].delete(0, "end")
                self.m_fields[name].insert(0, text)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_set(self, name: str, value: str) -> bool:
        """Hand a changed value over; False when it is the same or refused."""
        try:
            if value == self.__m_shown[name]:
                return False
            if self.__m_on_change(name, value):
                return True
            self.m_fields[name].delete(0, "end")
            self.m_fields[name].insert(0, self.__m_shown[name])
            return False
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
