"""What stands below a drawn network: one of several charts, with the switch between them."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.gru_list import GruList
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.population_view import PopulationView
from tools.vad_training.progress_chart import ProgressChart
from tools.vad_training.score_chart import ScoreChart
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.trait import Trait
from tools.vad_training.trait_library import TraitLibrary
from tools.vad_training.trait_view import TraitView


class RunCharts:
    """Takes two rows of the owner's panel. GRUs have no evolved population: a list stands there."""

    PROGRESS: str = "Progress"
    WINNERS: str = "Generations"
    POPULATION: str = "Population"
    TRAITS: str = "Traits"
    CROWD: int = 170  # height of the population: the drawing above needs its place too

    def __init__(
        self, panel: Any, scale: float, row: int, on_turn: Callable[[str], Any],
        on_step: Callable[[int], Any], on_generation: Callable[[int], Any],
        on_network: Callable[[Any, str, str], Any],
        on_gru: Callable[[str, str, dict[str, Any]], Any], root: Path,
        on_trait: Callable[[Trait | None], Any], on_named: Callable[[], Any],
    ) -> None:
        """Build all of them; the switch goes into this row, the chart below it.

        root is the specialists' folder, where the named traits lie.
        """
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_row: int = row
            self.m_head: Any = ui.CTkFrame(panel, fg_color="transparent")  # has room at its end
            self.m_head.grid(row=row, column=0, sticky="ew", padx=14, pady=(8, 2))
            self.m_head.grid_columnconfigure(1, weight=1)
            self.__m_view: Any = self.s_Switch(
                ui, self.m_head, [self.PROGRESS, self.WINNERS, self.POPULATION,
                                  self.TRAITS], on_turn)
            self.__m_view.grid(row=0, column=0, sticky="w")
            self.m_progress: ProgressChart = ProgressChart(panel, scale)
            self.m_progress.m_on_pick = on_step
            self.m_scores: ScoreChart = ScoreChart(panel, scale)
            self.m_scores.m_on_pick = on_generation
            self.m_crowd: PopulationView = PopulationView(panel, scale, on_network, self.CROWD)
            self.m_grus: GruList = GruList(panel, on_gru)
            self.m_traits: TraitView = TraitView(
                panel, TraitLibrary(root), on_trait, on_named)
            self.__m_views: dict[str, Any] = {
                self.PROGRESS: self.m_progress.m_widget, self.WINNERS: self.m_scores.m_widget,
                self.POPULATION: self.m_crowd.m_frame, "": self.m_grus.m_frame,
                self.TRAITS: self.m_traits.m_frame,
            }
            self.__m_view.set(self.PROGRESS)
            self.m_place(False)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize RunCharts: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Switch(ui: Any, parent: Any, names: list[str], command: Any) -> Any:
        """Return a row of buttons of which one is on."""
        try:
            return ui.CTkSegmentedButton(
                parent, values=names, command=command, font=T.s_Font(12), fg_color=T.RAISED,
                selected_color=T.ACCENT, selected_hover_color=T.ACCENT_LIGHT,
                unselected_color=T.RAISED,
            )
        except Exception:
            raise
        finally:
            pass

    def m_get(self) -> str:
        """Return the name of the chart that is picked."""
        try:
            return str(self.__m_view.get())
        except Exception:
            raise
        finally:
            pass

    def m_leave(self, name: str) -> bool:
        """Pick another chart instead of the population, which draws a network of its own."""
        try:
            crowd = self.m_get() == self.POPULATION
            if crowd:
                self.__m_view.set(name)
            return crowd
        except Exception:
            raise
        finally:
            pass

    def m_set(self, name: str) -> bool:
        """Pick a chart."""
        try:
            self.__m_view.set(name)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_place(self, gru: bool) -> bool:
        """Show the chart that is picked; gru: the training made GRUs."""
        try:
            name = self.m_get()
            wanted = "" if name == self.POPULATION and gru else name
            for key, widget in self.__m_views.items():
                if key == wanted:
                    widget.grid(row=self.__m_row + 1, column=0, sticky="ew", padx=8, pady=(2, 10))
                else:
                    widget.grid_remove()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
