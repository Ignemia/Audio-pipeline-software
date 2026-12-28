"""The traits that the drawn network has."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.pick_list import PickList
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.trait_library import TraitLibrary
from tools.vad_training.trait_pool import TraitPool
from tools.vad_training.trait_reader import TraitReader
from tools.vad_training.trait_store import TraitStore
from tools.vad_training.trait_words import TraitWords


class TraitList:
    """D: dominant, R: recessive. A click marks the neurons that carry the trait."""

    COLUMNS: tuple[tuple[str, int], ...] = (("Trait", 134), ("For", 84), ("", 22))
    NONE: str = "It has none of the traits that its round knows."
    NOTHING: str = "Its training knows no traits. Only NEAT rounds look for them."
    HELP: str = "D dominant, R recessive. Click one to see the neurons that carry it."

    def __init__(
        self, parent: Any, library: TraitLibrary, on_pick: Callable[[tuple[int, ...]], Any]
    ) -> None:
        """Build it; the owner places m_frame. on_pick gets the numbers of neurons."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_library: TraitLibrary = library
            self.__m_on_pick: Callable[[tuple[int, ...]], Any] = on_pick
            self.__m_neurons: dict[str, tuple[int, ...]] = {}
            self.__m_runner: Path = Path()  # its traits file
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(1, weight=1)
            self.m_words: Any = ui.CTkLabel(
                self.m_frame, text=self.NOTHING, font=T.s_Font(11), text_color=T.MUTED,
                anchor="w", justify="left", wraplength=264)
            self.m_words.grid(row=0, column=0, sticky="ew", pady=(0, 6))
            self.m_list: PickList = PickList(self.m_frame, self.COLUMNS, self.m_pick, True)
            self.m_list.m_frame.grid(row=1, column=0, sticky="nsew")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize TraitList: {exc}") from exc
        finally:
            pass

    def m_show(self, network: Any, folder: str) -> bool:
        """Show the traits of a network of the training in a folder; a GRU has none."""
        try:
            home = TraitPool.s_Folder(Path(folder)) if folder else Path()
            runner = TraitStore.s_Path(home) if folder else Path()
            if runner != self.__m_runner:
                self.__m_runner = runner
                self.__m_on_pick(())  # the marks of another runner's trait go
            known = TraitPool.s_Read(home) if folder else {}
            stored = TraitStore.s_All(runner) if folder else []
            traits = [trait for trait, _ in stored] or known.get("traits") or []
            found = TraitReader.s_Of(network, traits) if traits and hasattr(
                network, "connections") else []
            names = self.__m_library.m_names()
            times = stored[0][1] if stored else known.get("times", ())
            self.__m_neurons = {trait.m_key(): neurons for trait, neurons in found}
            self.m_words.configure(text=self.HELP if found else self.NONE if traits else (
                self.NOTHING))
            return self.m_list.m_show([(trait.m_key(), (
                names.get(TraitLibrary.s_Id(trait, times)) or TraitWords.s_Short(trait, times),
                TraitWords.s_Job(trait), trait.m_label()),
                "good" if trait.m_effect > 0.0 else "bad")
                for trait, _ in found])
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_pick(self, key: str) -> bool:
        """A trait was clicked."""
        try:
            self.__m_on_pick(self.__m_neurons[key] if key else ())
            return True
        except KeyError:
            return False
        finally:
            pass
