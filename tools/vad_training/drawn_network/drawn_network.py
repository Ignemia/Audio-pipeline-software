"""One network with its name, its numbers, its drawing, and the button to like it."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.chip_estimate import ChipEstimate
from tools.vad_training.favourite_button import FavouriteButton
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import Network_From_Genome, Network_From_Model
from tools.vad_training.network_stats import NetworkStats
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.trait import Trait
from tools.vad_training.trait_reader import TraitReader


class DrawnNetwork:
    """Takes the first three rows of the owner's panel. The facts go where the owner wants them."""

    def __init__(
        self, panel: Any, scale: float, data_dir: Path, like: FavouriteButton,
        on_facts: Callable[[str], Any], on_network: Callable[[Any, str], Any],
    ) -> None:
        """Build it; data_dir has the scenes that judge a network."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_like: FavouriteButton = like
            self.__m_on_facts: Callable[[str], Any] = on_facts
            self.__m_on_network: Callable[[Any, str], Any] = on_network  # and its folder
            self.__m_now: tuple[Any, str] = (None, "")
            panel.grid_rowconfigure(2, weight=1)
            self.m_head: Any = ui.CTkFrame(panel, fg_color="transparent")  # has room at its end
            self.m_head.grid(row=0, column=0, sticky="ew", padx=(16, 14), pady=(10, 6))
            self.m_head.grid_columnconfigure(0, weight=1)
            self.m_title: Any = ui.CTkLabel(
                self.m_head, text="", font=T.s_Font(15, True), text_color=T.TEXT, anchor="w"
            )
            self.m_title.grid(row=0, column=0, sticky="ew")
            self.m_stats: NetworkStats = NetworkStats(panel, data_dir)
            self.m_stats.m_frame.grid(row=1, column=0, sticky="ew", padx=(16, 14))
            self.m_canvas: NetworkCanvas = NetworkCanvas(panel, scale)
            self.m_canvas.m_widget.grid(row=2, column=0, sticky="nsew", padx=2)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DrawnNetwork: {exc}") from exc
        finally:
            pass

    def m_say(self, title: str, facts: str) -> bool:
        """Show the name of the network and tell the facts about it."""
        try:
            self.m_title.configure(text=title)
            self.__m_on_facts(facts)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_tell(self) -> bool:
        """Tell the owner which network is drawn, and the folder of its training."""
        try:
            return bool(self.__m_on_network(*self.__m_now))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_neurons(self, neurons: tuple[int, ...]) -> bool:
        """Mark some neurons of the drawn network."""
        try:
            if not neurons:
                return self.m_canvas.m_select(None)
            return self.m_canvas.m_select((*neurons, *neurons[-1:] * 2))  # never read as a link
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_mark(self, trait: Trait | None) -> bool:
        """Mark the neurons that carry a trait; none when the network has it not."""
        try:
            found = [] if trait is None else TraitReader.s_Of(self.__m_now[0], [trait])
            return self.m_neurons(found[0][1] if found else ())
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_none(self, column: str, facts: str, words: str) -> bool:
        """There is no network; words stand in its place."""
        try:
            self.m_say("", facts)
            self.m_stats.m_clear(column)
            self.m_canvas.m_show(None, words)
            self.__m_like.m_show(column, None)
            self.__m_now = None, ""
            self.m_tell()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_measure(
        self, column: str, entry: dict[str, Any] | None, network: Any, missing: str = "",
        size: dict[str, Any] | None = None, judged: Any = None,
    ) -> bool:
        """Show a network of a training, which is measured now; None: missing says why.

        judged is the same network with the place of its values, where that is known.
        """
        try:
            folder = Path(entry["folder"]) if entry else Path()
            self.m_stats.m_measure(column, entry, network if judged is None else judged, size)
            if network is None:
                view = None
            elif isinstance(network, dict):
                view = Network_From_Model(network)
            else:
                view = Network_From_Genome(network, MethodHandover.s_Times(folder))
            self.m_canvas.m_show(view, missing)
            self.__m_like.m_show(
                column, network, self.m_title.cget("text"), str(folder) if entry else "")
            self.__m_now = network, str(folder) if entry else ""
            self.m_tell()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_known(
        self, column: str, goals: StepGoals, values: dict[str, Any], model: Any, genome: Any,
        folder: str, missing: str, size: dict[str, Any] | None = None,
    ) -> bool:
        """Show the best network of a training: its model file, and values measured before."""
        try:
            if genome is not None and model:  # older trainings did not count its wiring
                size = {**(size or {}), **Population_Size(genome),
                        "chip": ChipEstimate.s_Whole(genome)}
            self.m_stats.m_show(column, goals, values, size)
            view = Network_From_Model(model) if model else None
            if view is not None and genome is not None:  # with its own neuron numbers
                view = Network_From_Genome(genome, MethodHandover.s_Times(Path(folder)))
            self.m_canvas.m_show(view, missing)
            self.__m_like.m_show(
                column, genome if model else None, self.m_title.cget("text"), folder)
            self.__m_now = genome if model else None, folder
            self.m_tell()
            return True
        except Exception:
            raise
        finally:
            pass
