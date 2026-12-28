"""The networks of a sound that the user likes; a click draws one."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.favourite_networks import FavouriteNetworks
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.pick_list import PickList
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.torch_module_host import TorchModuleHost


class FavouriteList:
    """The newest one first. The owner draws the network: on_pick(favourite)."""

    COLUMNS: tuple[tuple[str, int], ...] = (("Network", 176), ("Size", 72))
    NONE: str = ("No favourites yet. Press \u201cI like this one\u201d below a network: it stays "
                 "unchanged in every NEAT and HYBRID round of this sound and has children there.")
    HELP: str = "They breed in every NEAT and HYBRID round of this sound until you take them back."

    def __init__(
        self, parent: Any, store: FavouriteNetworks, on_pick: Callable[[LikedNetwork], Any]
    ) -> None:
        """Build it; the owner places m_frame."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: FavouriteNetworks = store
            self.__m_on_pick: Callable[[LikedNetwork], Any] = on_pick
            self.__m_known: tuple[str, set[str]] = ("", set())
            self.__m_all: dict[str, LikedNetwork] = {}
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(1, weight=1)
            self.m_words: Any = ui.CTkLabel(
                self.m_frame, text=self.NONE, font=T.s_Font(11), text_color=T.MUTED, anchor="w",
                justify="left", wraplength=264)
            self.m_words.grid(row=0, column=0, sticky="ew", pady=(0, 6))
            self.m_list: PickList = PickList(self.m_frame, self.COLUMNS, self.m_pick)
            self.m_list.m_frame.grid(row=1, column=0, sticky="nsew")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize FavouriteList: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Place(liked: LikedNetwork) -> str:
        """Return in a few words where a favourite is from: "1.2 \u00b7 batch 3, generation 14"."""
        try:
            what = liked.m_origin.split(" \u00b7 ")[-1]
            stage = Path(liked.m_folder).name.removeprefix("stage").replace("-", ".")
            known = stage.replace(".", "").isdigit()
            return f"{stage} \u00b7 {what}" if known else what
        except Exception:
            raise
        finally:
            pass

    def m_show(self, column: str, picked: str = "") -> bool:
        """Show the favourites of a sound; files are read only when there are other ones."""
        try:
            known = column, self.__m_store.m_marks(column)
            if known != self.__m_known:
                self.__m_known = known
                self.__m_all = {one.m_mark: one for one in self.__m_store.m_all(column)}
                self.m_words.configure(text=self.HELP if self.__m_all else self.NONE)
            lines: list[tuple[str, tuple[str, ...], str]] = []
            for mark, liked in self.__m_all.items():
                size = Population_Size(liked.m_genome)
                lines.append((mark, (
                    self.s_Place(liked), f"{size['neurons']:,} / {size['links']:,}"), "good"))
            return self.m_list.m_show(lines, picked)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_pick(self, mark: str) -> bool:
        """A line was clicked."""
        try:
            self.__m_on_pick(self.__m_all[mark])
            return True
        except KeyError:
            return False
        finally:
            pass
