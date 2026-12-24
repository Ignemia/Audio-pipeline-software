"""The button "Automatic view": the window goes to the best network on its own."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.evolution_overview_tab import EvolutionOverviewTab
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.view_chooser import ViewChooser
from tools.vad_training.window_memory import WindowMemory


class AutomaticView:
    """While on, the method tab of the chosen run is in front, with that run's front runner.

    A front runner is the best network its run has found, so later and worse generations do not
    show. Anything chosen by hand switches it off. Whether it is on is remembered.
    """

    MEMORY: str = "automatic_view"
    LABEL: str = "Automatic view"
    LABEL_ON: str = "\u2713 Automatic view"
    WIDTH: int = 150
    HEIGHT: int = 34

    def __init__(
        self, parent: Any, memory: WindowMemory, tabs: Any,
        pages: dict[str, EvolutionOverviewTab], show_tab: Callable[[str], Any],
    ) -> None:
        """Build m_button, which the owner places, and watch the tabs and method pages."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_memory: WindowMemory = memory
            self.__m_tabs: Any = tabs
            self.__m_pages: dict[str, EvolutionOverviewTab] = pages
            self.__m_show_tab: Callable[[str], Any] = show_tab
            self.__m_chooser: ViewChooser = ViewChooser()
            self.__m_on: bool = memory.m_get(self.MEMORY) is True
            self.m_button: Any = ui.CTkButton(
                parent, command=self.m_press, width=self.WIDTH, height=self.HEIGHT,
                corner_radius=8, font=T.s_Font(13),
            )
            tabs.configure(command=self.m_choose_tab)
            for page in pages.values():
                page.m_on_hand = self.m_off
            self.__m_draw()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize AutomaticView: {exc}") from exc
        finally:
            pass

    def m_press(self) -> bool:
        """Switch on or off; switched on, it goes to the chosen network at once."""
        try:
            if self.__m_on:
                return self.m_off()
            self.__m_on = True
            self.__m_memory.m_set(self.MEMORY, True)
            self.__m_draw()
            self.__m_show_tab(self.__m_tabs.get())
            return True
        except Exception:
            return False
        finally:
            pass

    def m_off(self) -> bool:
        """Stop following: the user chose something by hand."""
        try:
            if not self.__m_on:
                return True
            self.__m_on = False
            self.__m_memory.m_set(self.MEMORY, False)
            return self.__m_draw()
        except Exception:
            return False
        finally:
            pass

    def m_choose_tab(self, name: str) -> bool:
        """A tab was clicked: switch off and show it."""
        try:
            self.m_off()
            return bool(self.__m_show_tab(name))
        except Exception:
            return False
        finally:
            pass

    def m_follow(self, phases: list[tuple[str, list[dict[str, Any]]]], shown: str) -> bool:
        """Pick the chosen run on its page; True when that brought another tab to the front.

        shown is the tab now in front. The other tab is brought up with show_tab, which
        refreshes it, so the caller has nothing left to draw then.
        """
        try:
            if not self.__m_on:
                return False
            name, folder = self.__m_chooser.m_choose(phases)
            page = self.__m_pages.get(name)
            if page is None:
                return False
            page.m_follow(folder)
            if name == shown:
                return False
            self.__m_show_tab(name)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_draw(self) -> bool:
        """Show on the button whether it is on."""
        try:
            self.m_button.configure(
                text=self.LABEL_ON if self.__m_on else self.LABEL,
                fg_color=T.ACCENT if self.__m_on else T.RAISED,
                hover_color=T.ACCENT_LIGHT if self.__m_on else T.BORDER,
            )
            return True
        except Exception:
            return False
        finally:
            pass
