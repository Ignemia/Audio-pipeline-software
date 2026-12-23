"""Copies a GRU into a network of gated neurons and makes that small enough for HYBRID."""

import json
import time
from pathlib import Path
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.champion_translator.utils import (
    Translator_Exercise,
    Translator_Pattern,
    Translator_Sizes,
)
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer.utils import Formant_Store_Evolved
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.gru_converter import GruConverter
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.teacher_judge import TeacherJudge
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class ChampionTranslator:
    """The full copy answers like the GRU but has far too many links to breed with.

    So smaller copies, made of its most important units and strongest links, train side by side on
    its answers and by its rule. The smallest one that lost at most a tenth of the GRU's rating is
    handed on. When none is good enough the full copy goes, so that limit always holds.
    """

    MINUTES: float = 2.5
    WORST: float = 0.10
    FIRST: float = 0.35  # part of the time before the last links are cut
    REPORT_SECONDS: float = 2.0

    def __init__(self, store: FormantFeatureStore) -> None:
        """Bind the training data."""
        try:
            self.__m_store: FormantFeatureStore = store
            self.__m_torch: Any = None
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(Path())
            self.__m_steps: int = 0
            self.__m_told: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize ChampionTranslator") from exc
        finally:
            pass

    def m_translate(
        self, gru_path: str, folder: Path, minutes: float = MINUTES
    ) -> ServiceResult[str]:
        """Write the translation into folder like a HYBRID run; returns its model file."""
        try:
            folder.mkdir(parents=True, exist_ok=True)
            self.__m_link = EvolutionRunFolder(folder)
            self.__m_link.m_write_status(
                state="running", kind="hybrid", budget_seconds=60.0 * minutes, trained_seconds=0.0
            )
            TrainingSettings("hybrid").m_save(folder)
            self.__m_torch = TorchModuleHost().m_require("torch")
            self.__m_torch.manual_seed(0)
            data = FormantTensorData(self.__m_store, self.__m_torch)
            stored = GruPlayer.s_Read(self.__m_torch, Path(gru_path))
            judge = TeacherJudge(self.__m_torch, data, TrainingRating.s_Load(folder))
            versions = self.__m_shrink(stored, data, judge, Translator_Pattern(folder), minutes)
            if not versions:
                return ServiceResult.s_Err("stopped", StatusCode.ERROR)
            own = judge.m_rate_gru(stored)
            chosen = None
            for genome, facts in zip(versions, self.__m_judged(judge, versions), strict=True):
                rating = judge.m_rule.m_rate(facts)
                lost = 1.0 - rating / max(1e-9, own)
                size = Population_Size(genome)
                print(f"{size['neurons']} neurons, {size['links']} links: rating {own:.3f} -> "
                      f"{rating:.3f}", flush=True)
                if lost <= self.WORST or chosen is None:  # the full copy comes first
                    chosen = genome, {**facts, **size}, rating, lost
            if chosen is None:
                raise RuntimeError("no version was judged")
            return self.__m_save(folder, data, *chosen)
        except Exception as exc:
            self.__m_link.m_write_status(state="failed")
            return ServiceResult.s_Err(f"Translation failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_judged(self, judge: TeacherJudge, versions: list[Any]) -> list[dict[str, Any]]:
        """Return the facts of every version; the full copy is far larger, so it runs alone."""
        try:
            return judge.m_facts(versions[:1]) + (
                judge.m_facts(versions[1:]) if len(versions) > 1 else []
            )
        except Exception:
            raise
        finally:
            pass

    def __m_shrink(
        self, stored: dict[str, Any], data: FormantTensorData, judge: TeacherJudge, pattern: Any,
        minutes: float,
    ) -> list[Any]:
        """Return the full copy and trained smaller ones, largest first; empty after a stop."""
        try:
            train = data.m_get("train")
            sound = train[0][:48, :300].float().cpu().numpy()
            full = GruConverter.s_ToEvolved(stored, pattern, sound)
            layers = LayerDepthBuilder.s_Depth(full)
            family, limits = [], []
            for units, links in Translator_Sizes(stored["head"]["weight"].shape[1], layers):
                small = GruConverter.s_ToEvolved(stored, pattern, sound, (units,) * layers)
                before = Population_Size(small)["links"]
                self.s_Cut(small, round((before * min(before, links)) ** 0.5))
                family.append(small)
                limits.append(links)
            teacher = GruPlayer(self.__m_torch, stored, train[0].device)
            began = time.time()
            for share, falling in ((self.FIRST, False), (1.0 - self.FIRST, True)):
                trained = Translator_Exercise(
                    self.__m_torch, family, teacher, train, judge.m_rule, 60.0 * minutes * share,
                    falling, lambda: self.__m_obey(began),
                )
                if trained is None:
                    return []
                family, steps = trained
                self.__m_steps += steps
                if not falling:
                    for genome, links in zip(family, limits, strict=True):
                        self.s_Cut(genome, links)
            return [full, *(judge.m_open(genome) for genome in family)]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Cut(genome: Any, links: int) -> bool:
        """Take the weakest links away until so many are left."""
        try:
            now = Population_Size(genome)["links"]
            return now > links and NetworkSimplifier.s_Cut(genome, 1.0 - links / now) > 0
        except Exception:
            raise
        finally:
            pass

    def __m_obey(self, began: float) -> bool:
        """Report the time and look for a stop; False ends the training."""
        try:
            if self.__m_link.m_obey() < 0.0:
                return False
            if time.time() - self.__m_told > self.REPORT_SECONDS:
                self.__m_told = time.time()
                self.__m_link.m_write_status(trained_seconds=round(self.__m_told - began, 1))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_save(
        self, folder: Path, data: FormantTensorData, genome: Any, facts: dict[str, Any],
        rating: float, lost: float,
    ) -> ServiceResult[str]:
        """Write the network, one history line and the status."""
        try:
            error = max(1e-6, 1.0 - rating)
            note = {"kind": "hybrid", "facts": facts, "dev_auc": TrainingRating.s_Opening(facts),
                    "hidden_layers": LayerDepthBuilder.s_Depth(genome)}
            path = Formant_Store_Evolved(folder, genome, data.m_scale, error, note)
            record = {"step": self.__m_steps, "batch_loss": error, "dev_loss": error,
                      "best_dev_loss": error, "dev_auc": TrainingRating.s_Opening(facts)}
            history = folder / EvolutionRunStore.HISTORY_FILE
            EvolutionRunFolder.s_Write(history, (json.dumps(record) + "\n").encode("utf-8"))
            self.__m_link.m_write_status(
                state="finished", facts=facts, step=self.__m_steps,
                **{ChampionSeeder.COPIED: round(max(0.0, lost), 4)},
            )
            text = f"{facts['neurons']} neurons, {facts['links']} links, {lost:.1%} of the rating"
            return ServiceResult.s_Ok(path, f"the GRU was copied: {text} lost")
        except Exception:
            raise
        finally:
            pass
