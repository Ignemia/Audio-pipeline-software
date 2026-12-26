"""Reads the real trainings for the trial; it writes nothing."""

import time
from pathlib import Path
from typing import Any

from tools.desktop_ui.network_drawing.utils import Drawing_Prepare
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.model_history import ModelHistory
from tools.vad_training.models_page import ModelsPage
from tools.vad_training.models_page.utils import (
    Models_Newest,
    Models_Scored,
    Models_Trainings,
    Models_Work,
)
from tools.vad_training.network_canvas.utils import Network_From_Genome, Network_From_Model
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.studio_settings import StudioSettings
from tools.viewer_trial.trial_news import TrialNews


class TrialSource:
    """Used by one thread only. A network is worked out once and kept while it is the same."""

    def __init__(self, runs: Path) -> None:
        """Bind the runs folder."""
        try:
            self.__m_store: EvolutionRunStore = EvolutionRunStore(Path(runs))
            self.__m_special: SpecialistRound = SpecialistRound(self.__m_store, Path(runs).parent)
            self.__m_history: ModelHistory = ModelHistory(self.__m_special, self.__m_store)
            self.__m_mark: tuple[Any, ...] = ()
            self.__m_view: dict[str, Any] | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize TrialSource") from exc
        finally:
            pass

    def m_read(self, column: str, picked: str) -> TrialNews:
        """Return the trainings of a network, how far it is, and the picked training's best."""
        try:
            begin = time.perf_counter()
            settings = StudioSettings(self.__m_special.m_root)
            ShownSchemes.s_Use(settings.m_scheme(StudioSettings.STAGE),
                               settings.m_scheme(StudioSettings.WHOLE),
                               StageRule.s_Size(settings.m_root, StudioSettings.SINGLE))
            rows, now = self.__m_special.m_rows(), max(self.__m_history.m_programs(), default=0)
            entries = [Models_Scored(entry, column, rows, now)
                       for entry in self.__m_history.m_entries(column)]
            front = self.__m_history.m_front(column)
            known = {entry["key"]: entry for entry in entries}
            if picked not in known and picked != ModelsPage.FRONT:
                picked = ModelsPage.NEWEST
            entry = front if picked == ModelsPage.FRONT else known.get(
                picked, entries[0] if entries else front)
            title, message = self.__m_network(entry, column)
            return TrialNews(
                m_column=column, m_picked=picked, m_title=title, m_message=message,
                m_lines=tuple(Models_Trainings(entries, ModelsPage.NEWEST, ModelsPage.FRONT)),
                m_view=self.__m_view, m_mark=self.__m_mark,
                m_progress=Models_Work(column, rows, "")[1],
                m_read_ms=1000.0 * (time.perf_counter() - begin),
            )
        except Exception as exc:
            raise RuntimeError(f"the trainings cannot be read: {exc}") from exc
        finally:
            pass

    def __m_network(self, entry: dict[str, Any] | None, column: str) -> tuple[str, str]:
        """Work out the network of a training if it is another one; returns title and message."""
        try:
            if entry is None:
                self.__m_mark, self.__m_view = (column,), None
                return "", ModelsPage.NOTHING
            folder, row = Path(entry["folder"]), self.__m_history.m_row(entry, column)
            title, mark = str(row["name"]), (entry["key"], row["best"], row["state"])
            if mark == self.__m_mark:
                return title, "" if self.__m_view else ModelsPage.NOTHING
            model, view = self.__m_store.m_read_model(folder), None
            if model is not None:
                view = Network_From_Model(model)
            else:  # nothing was measured yet: the best one tested so far
                page = Models_Newest(EvolutionRunFolder(folder),
                                     self.__m_store.m_read_history(folder))
                if page is not None:
                    network, mark = page["network"], (*mark, page["generation"], page["error"])
                    view = Network_From_Model(network) if isinstance(network, dict) else (
                        Network_From_Genome(network, MethodHandover.s_Times(folder)))
            if mark != self.__m_mark:
                self.__m_view = None if view is None else Drawing_Prepare(view)
                self.__m_mark = mark
            return title, "" if self.__m_view else ModelsPage.NOTHING
        except Exception:
            raise
        finally:
            pass
