"""The pages of the training window."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.vad_training.design_store import DesignStore
from tools.vad_training.evolution_home_tab import EvolutionHomeTab
from tools.vad_training.evolution_overview_tab import EvolutionOverviewTab
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.network_design_tab import NetworkDesignTab
from tools.vad_training.network_trial import NetworkTrial
from tools.vad_training.pretrain_job import PretrainJob
from tools.vad_training.rating_tab import RatingTab
from tools.vad_training.rounds_tab import RoundsTab
from tools.vad_training.specialists_tab import SpecialistsTab
from tools.vad_training.window_memory import WindowMemory


class MonitorPages:
    """Builds every page once; the window shows one of them at a time."""

    HOME: str = "Overview"
    ROUNDS: str = "Rounds"
    SPECIALISTS: str = "Specialists"
    DESIGN: str = "Design"
    RATING: str = "Rating"

    def __init__(
        self, body: Any, store: EvolutionRunStore, methods: list[str], data_dir: Path,
        scale: float, memory: WindowMemory, on_edit: Callable[..., Any],
        on_start: Callable[[dict[str, Any]], Any], on_message: Callable[[str], Any],
    ) -> None:
        """Build the pages inside body; methods are the names of the phases of a round."""
        try:
            self.m_home: EvolutionHomeTab = EvolutionHomeTab(
                body, store, scale, on_edit, on_message
            )
            self.m_methods: dict[str, EvolutionOverviewTab] = {
                name: EvolutionOverviewTab(
                    body, store, name, scale, on_edit, on_start, on_message, memory
                )
                for name in methods
            }
            self.m_design: NetworkDesignTab = NetworkDesignTab(
                body, NetworkTrial(data_dir), scale, DesignStore(store.m_root),
                PretrainJob(store.m_root, data_dir),
            )
            self.m_rounds: RoundsTab = RoundsTab(
                body, store, scale, on_edit, on_start, on_message, memory
            )
            self.m_specialists: SpecialistsTab = SpecialistsTab(
                body, store, data_dir, scale, on_message, memory
            )
            self.m_rating: RatingTab = RatingTab(body, store, on_message, memory)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize MonitorPages: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Titles(methods: list[str]) -> list[str]:
        """Return the names of all tabs in their order."""
        try:
            pages = MonitorPages
            return [pages.HOME, *methods, pages.ROUNDS, pages.SPECIALISTS, pages.DESIGN,
                    pages.RATING]
        except Exception:
            raise
        finally:
            pass

    def m_frames(self) -> dict[str, Any]:
        """Return every page's frame by tab name."""
        try:
            return {
                **{name: tab.m_frame for name, tab in self.m_methods.items()},
                self.HOME: self.m_home.m_frame,
                self.DESIGN: self.m_design.m_frame,
                self.RATING: self.m_rating.m_frame,
                self.ROUNDS: self.m_rounds.m_frame,
                self.SPECIALISTS: self.m_specialists.m_frame,
            }
        except Exception:
            return {}
        finally:
            pass
