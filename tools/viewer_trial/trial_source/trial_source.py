"""Reads the real trainings for the trial; it writes nothing."""

import time
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants
from tools.desktop_ui.network_drawing.utils import Drawing_Prepare
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.model_history import ModelHistory
from tools.vad_training.models_page import ModelsPage
from tools.vad_training.models_page.utils import (
    Models_Card,
    Models_Curve,
    Models_Facts,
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
from tools.vad_training.training_program import TrainingProgram
from tools.viewer_trial.sound_news import SoundNews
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
            entry = entry and Models_Scored(entry, column, rows, now)
            records = self.__m_store.m_read_history(Path(entry["folder"])) if entry else []
            return TrialNews(
                m_column=column, m_picked=picked, m_title=title, m_message=message,
                m_lines=tuple(Models_Trainings(entries, ModelsPage.NEWEST, ModelsPage.FRONT)),
                m_view=self.__m_view, m_mark=self.__m_mark,
                m_sounds=self.__m_sounds(rows, now),
                m_facts=Models_Facts(
                    column, entry, self.__m_history.m_row(entry, column), None,
                    self.__m_history.m_programs().get(entry["program"], "")) if entry else "",
                m_generations=self.s_Generations(records),
                m_steps=tuple(self.__m_steps(entries, entry)) if entry else (),
                m_read_ms=1000.0 * (time.perf_counter() - begin),
            )
        except Exception as exc:
            raise RuntimeError(f"the trainings cannot be read: {exc}") from exc
        finally:
            pass

    def __m_sounds(self, rows: list[dict[str, Any]], now: int) -> tuple[SoundNews, ...]:
        """Return what the six cards say."""
        try:
            found = []
            for column in TrainingProgram.COLUMNS:
                made = [one for one in self.__m_history.m_entries(column) if one["program"] == now]
                points, stage, (work, tone), goal = Models_Card(column, rows, made)
                found.append(SoundNews(
                    points, stage, work, tone, goal, Models_Work(column, rows, "")[1]))
            return tuple(found)
        except Exception:
            raise
        finally:
            pass

    def __m_steps(
        self, entries: list[dict[str, Any]], entry: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Return all rounds of the program that a training belongs to, the oldest first."""
        try:
            same = [one for one in entries if one["program"] == entry["program"]
                    and (one["home"] is None or one["folder"] == one["home"].m_path)]
            return Models_Curve(self.__m_store, list(reversed(same)))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Generations(
        records: list[dict[str, Any]]
    ) -> tuple[tuple[str, tuple[str, ...], str], ...]:
        """Return the generations as GenerationTable lists them, the newest first."""
        try:
            lines, lowest = [], float("inf")
            for index, record in enumerate(records):
                best, gradient = float(record.get("best_dev_loss", 0.0)), "step" in record
                ahead, lowest = best < lowest, best
                hidden = int(record.get("nodes", 0)) - FormantVadConstants.OUTPUT_COUNT
                mine = bool(record.get("hand_made"))
                lines.append((str(index), (
                    f"{int(record['step' if gradient else 'generation']):,}",
                    f"{record.get('dev_loss', best):.3f}",
                    "" if gradient or hidden < 0 else str(hidden),
                    f"{record['links']:,}" if "links" in record else "",
                    "yours" if mine else "new best" if ahead else ""), "good" if ahead else ""))
            return tuple(reversed(lines))
        except Exception:
            raise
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
