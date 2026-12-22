"""The list of saved designs, with the buttons to save one and to take waiting ones back."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.vad_training.design_store import DesignStore
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class DesignLibrary:
    """Choosing an entry opens it; what was on the drawing board is saved first."""

    PICK: str = "Open a saved design"
    EMPTY: str = "No saved designs yet"

    def __init__(
        self, parent: Any, store: DesignStore, on_open: Callable[[Path], Any],
        on_save: Callable[[], Any],
    ) -> None:
        """Build the menu, the Save button and the line about waiting designs."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: DesignStore = store
            self.__m_on_open: Callable[[Path], Any] = on_open
            self.__m_files: dict[str, Path] = {}
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            look = {"height": 30, "font": T.s_Font(12), "fg_color": T.RAISED, "corner_radius": 8}
            self.__m_menu: Any = ui.CTkOptionMenu(
                self.m_frame, values=[self.EMPTY], command=self.__m_chosen, button_color=T.BORDER,
                button_hover_color=T.ACCENT, dropdown_fg_color=T.RAISED,
                dropdown_font=T.s_Font(12), dynamic_resizing=False, **look,
            )
            self.__m_menu.grid(row=0, column=0, columnspan=2, sticky="ew")
            self.__m_save: Any = ui.CTkButton(
                self.m_frame, text="Save this design", command=on_save, hover_color=T.BORDER,
                **look,
            )
            self.__m_save.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
            self.__m_waiting: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.MUTED, anchor="w",
                justify="left", wraplength=180,
            )
            self.__m_back: Any = ui.CTkButton(
                self.m_frame, text="Take back", command=self.__m_withdraw, width=74,
                hover_color=T.BORDER, **{**look, "height": 24, "font": T.s_Font(11)},
            )
            self.__m_waiting.grid(row=2, column=0, sticky="ew", pady=(6, 0))
            self.__m_back.grid(row=2, column=1, sticky="e", pady=(6, 0))
            self.m_refresh()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DesignLibrary: {exc}") from exc
        finally:
            pass

    def m_refresh(self) -> bool:
        """Show the designs and the runners that still have one coming."""
        try:
            files = dict(self.__m_store.m_list())
            if files != self.__m_files or not files:
                self.__m_files = files
                self.__m_menu.configure(values=list(files) or [self.EMPTY])
                self.__m_menu.set(self.PICK if files else self.EMPTY)
            waiting = self.__m_store.m_count_waiting()
            if waiting:
                names = ", ".join(
                    name if count == 1 else f"{name} ({count})" for name, count in waiting.items()
                )
                self.__m_waiting.configure(text=f"Waiting for the next start of {names}")
                self.__m_waiting.grid()
                self.__m_back.grid()
            else:
                self.__m_waiting.grid_remove()
                self.__m_back.grid_remove()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_enable_save(self, on: bool) -> bool:
        """Save works only with a network on the drawing board."""
        try:
            self.__m_save.configure(state="normal" if on else "disabled")
            return on
        except Exception:
            return False
        finally:
            pass

    def __m_chosen(self, title: str) -> bool:
        """An entry was picked."""
        try:
            path = self.__m_files.get(title)
            self.__m_menu.set(self.PICK if self.__m_files else self.EMPTY)
            return path is not None and bool(self.__m_on_open(path))
        except Exception:
            return False
        finally:
            pass

    def __m_withdraw(self) -> bool:
        """Nothing that waits is sent any more."""
        try:
            self.__m_store.m_withdraw()
            return self.m_refresh()
        except Exception:
            return False
        finally:
            pass
