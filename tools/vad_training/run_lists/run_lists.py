"""What stands next to a network: its facts and generations, batches, favourites or traits."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.batch_view import BatchView
from tools.vad_training.favourite_list import FavouriteList
from tools.vad_training.favourite_networks import FavouriteNetworks
from tools.vad_training.generation_table import GenerationTable
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.trait_library import TraitLibrary
from tools.vad_training.trait_list import TraitList


class RunLists:
    """One of four tabs; the owner places m_frame."""

    NETWORK: str = "Network"
    BATCHES: str = "Batches"
    FAVOURITES: str = "Favourites"
    TRAITS: str = "Traits"
    HIDDEN: tuple[str, ...] = ("batch",)  # which sounds: the other tab tells that better

    def __init__(
        self, parent: Any, special: SpecialistRound, on_generation: Callable[[int], Any],
        on_batch: Callable[[int, int], Any], on_favourite: Callable[[LikedNetwork], Any],
        on_neurons: Callable[[tuple[int, ...]], Any],
    ) -> None:
        """Build the tabs."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(2, weight=1)
            self.__m_tabs: Any = ui.CTkSegmentedButton(
                self.m_frame, values=[self.NETWORK, self.BATCHES, self.FAVOURITES, self.TRAITS],
                command=self.m_turn,
                font=T.s_Font(12), fg_color=T.RAISED, selected_color=T.ACCENT,
                selected_hover_color=T.ACCENT_LIGHT, unselected_color=T.RAISED,
            )
            self.__m_tabs.grid(row=0, column=0, sticky="w", pady=(0, 8))
            self.m_facts: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(12), text_color=T.TEXT, justify="left",
                anchor="nw", wraplength=270,
            )
            self.m_table: GenerationTable = GenerationTable(
                self.m_frame, on_generation, self.HIDDEN)
            self.m_batches: BatchView = BatchView(self.m_frame, on_batch)
            self.m_favourites: FavouriteList = FavouriteList(
                self.m_frame, FavouriteNetworks(special.m_root), on_favourite)
            self.m_traits: TraitList = TraitList(
                self.m_frame, TraitLibrary(special.m_root), on_neurons)
            self.__m_shown: tuple[Any, ...] = ()
            self.m_turn(self.NETWORK)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize RunLists: {exc}") from exc
        finally:
            pass

    def m_turn(self, name: str) -> bool:
        """Show a tab."""
        try:
            self.__m_tabs.set(name)
            batches = name == self.BATCHES
            for widget in (self.m_facts, self.m_table.m_frame, self.m_batches.m_frame,
                           self.m_favourites.m_frame, self.m_traits.m_frame):
                widget.grid_remove()
            if name != self.NETWORK:  # they need the room, and tell error and size themselves
                shown: Any = {self.BATCHES: self.m_batches, self.FAVOURITES: self.m_favourites,
                              self.TRAITS: self.m_traits}[name]
                shown.m_frame.grid(row=1, column=0, rowspan=2, sticky="nsew")
            else:
                self.m_facts.grid(row=1, column=0, sticky="ew", pady=(0, 8))
                self.m_table.m_frame.grid(row=2, column=0, sticky="nsew")
            return self.m_batches.m_show(*self.__m_shown) if batches and self.__m_shown else True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_show(
        self, entry: dict[str, Any] | None, records: list[dict[str, Any]],
        row: dict[str, Any] | None = None,
    ) -> bool:
        """Show a training as it stands; None: there is none."""
        try:
            self.m_table.m_show(entry["key"] if entry else "", records)
            self.__m_shown = (
                Path(entry["folder"]) if entry else Path(), records,
                (row or {}).get("status") or {}, (row or {}).get("state") in ("running", "paused"))
            if self.__m_tabs.get() != self.BATCHES:
                return True
            return self.m_batches.m_show(*self.__m_shown)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
