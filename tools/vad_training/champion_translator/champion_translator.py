"""Copies a GRU into a network of gated neurons and makes that small enough for HYBRID."""

import json
import pickle
import time
from pathlib import Path
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from tools.app_log import AppLog
from tools.vad_training.answer_wiring import AnswerWiring
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.champion_translator.utils import (
    Translator_Exercise,
    Translator_Pattern,
    Translator_Variants,
)
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer.utils import Formant_Store_Evolved
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.gru_converter import GruConverter
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.specialist_founder import SpecialistFounder
from tools.vad_training.teacher_judge import TeacherJudge
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class ChampionTranslator:
    """The full copy answers like the GRU but has far too many links to breed with.

    So many smaller versions, made of its most important units and strongest links, are tried: each
    batch of them trains for a moment on the GRU's answers. The best ones then train longer, and
    the version that scores highest, size included, is handed on to HYBRID.
    """

    JUDGED: int = 8  # versions on the dev scenes at once: memory
    FIRST: float = 0.35  # part of the finalists' training before their last links are cut
    REPORT_SECONDS: float = 2.0

    def __init__(self, store: FormantFeatureStore) -> None:
        """Bind the training data."""
        try:
            self.__m_store: FormantFeatureStore = store
            self.__m_torch: Any = None
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(Path())
            self.__m_steps: int = 0
            self.__m_told: float = 0.0
            self.__m_values: dict[str, float] = dict(RoundClock.STANDARD)
        except Exception as exc:
            raise RuntimeError("Failed to initialize ChampionTranslator") from exc
        finally:
            pass

    def m_translate(
        self, gru_path: str, folder: Path, minutes: float = 0.0,
        values: dict[str, float] | None = None,
    ) -> ServiceResult[str]:
        """Write the translation into folder like a HYBRID run; returns its model file.

        values are those of RoundClock; without them they are read from the runs folder.
        """
        try:
            folder.mkdir(parents=True, exist_ok=True)
            self.__m_link = EvolutionRunFolder(folder)
            self.__m_values = values or RoundClock(
                EvolutionRunStore(folder.parent.parent)
            ).m_get()
            minutes = minutes or self.__m_values[RoundClock.SEARCH]
            self.__m_link.m_write_status(
                state="running", kind="hybrid", budget_seconds=60.0 * minutes, trained_seconds=0.0
            )
            RunActivity.s_Say("copying the GRU into a small network")
            TrainingSettings("hybrid").m_save(folder)
            self.__m_torch = TorchModuleHost().m_require("torch")
            self.__m_torch.manual_seed(0)
            data = FormantTensorData(self.__m_store, self.__m_torch)
            stored = GruPlayer.s_Read(self.__m_torch, Path(gru_path))
            judge = TeacherJudge(self.__m_torch, data, TrainingRating.s_Load(folder))
            versions = self.__m_search(stored, data, judge, Translator_Pattern(folder), minutes)
            if not versions:
                return ServiceResult.s_Err("stopped", StatusCode.ERROR)
            own = judge.m_rate_gru(stored)
            judged = []
            for genome, facts in zip(versions, self.__m_judged(judge, versions), strict=True):
                size = Population_Size(genome)
                facts = {**facts, **size}
                rating = judge.m_rule.m_rate(facts)
                judged.append((TrainingRating.s_Load(folder).m_worth(facts), genome, facts, rating))
                print(f"{size['neurons']} neurons, {size['links']} links: rating {own:.3f} -> "
                      f"{rating:.3f}", flush=True)
            _, genome, facts, rating = max(  # one that never opens would win by refusing
                judged, key=lambda entry: (MethodHandover.s_Hears(entry[2]), entry[0]))
            chosen = genome, facts, rating, 1.0 - rating / max(1e-9, own)
            return self.__m_save(folder, data, *chosen)
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.__m_link.m_write_status(state="failed")
            return ServiceResult.s_Err(f"Translation failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_judged(self, judge: TeacherJudge, versions: list[Any]) -> list[dict[str, Any]]:
        """Return the facts of every version, a few at a time; the first runs alone.

        The first one given may be the full copy, which is far larger than the others.
        """
        try:
            if self.__m_torch.cuda.is_available():  # training leaves memory cached
                self.__m_torch.cuda.empty_cache()
            facts = judge.m_facts(versions[:1])
            for first in range(1, len(versions), self.JUDGED):
                facts += judge.m_facts(versions[first : first + self.JUDGED])
            return facts
        except Exception:
            raise
        finally:
            pass

    def __m_search(
        self, stored: dict[str, Any], data: FormantTensorData, judge: TeacherJudge, pattern: Any,
        minutes: float,
    ) -> list[Any]:
        """Return the full copy and the trained best smaller versions; empty after a stop."""
        try:
            train = data.m_get("train")
            sound = train[0][:48, :300].float().cpu().numpy()
            single = NetworkShape.s_IsSingle()
            full = GruConverter.s_ToEvolved(stored, pattern, sound)
            full = SpecialistFounder.s_Single(full) if single else full
            plan, home = TrainingSettings("gru"), self.__m_link.m_path
            AnswerWiring.s_Family([full], plan, home, True)
            layers = LayerDepthBuilder.s_Depth(full)
            teacher = GruPlayer(self.__m_torch, stored, train[0].device)
            began, copies = time.time(), {}
            values = self.__m_values
            size, finalists = int(values[RoundClock.BATCH]), int(values[RoundClock.FINALISTS])
            plans = Translator_Variants(stored["head"]["weight"].shape[1], layers, values)
            screen = 60.0 * minutes * values[RoundClock.SCREEN] / 100.0
            batches = -(-len(plans) // size)
            best: list[tuple[float, int, Any, int]] = []
            for first in range(0, len(plans), size):
                if first and time.time() - began > screen:
                    break
                family, limits = [], []
                for units, links in plans[first : first + size]:
                    if units not in copies:
                        made = GruConverter.s_ToEvolved(
                            stored, pattern, sound, (units,) * layers
                        )
                        copies[units] = SpecialistFounder.s_Single(made) if single else made
                    small = pickle.loads(pickle.dumps(copies[units]))  # our own object
                    self.s_Cut(small, links)
                    family.append(small)
                    limits.append(links)
                AnswerWiring.s_Family(family, plan, home, True)
                trained = Translator_Exercise(
                    self.__m_torch, family, teacher, train, judge.m_rule, screen / batches,
                    False, lambda: self.__m_obey(began),
                )
                if trained is None:
                    return []
                family, steps = trained
                self.__m_steps += steps
                rule = TrainingRating.s_Load(self.__m_link.m_path)
                for number, (genome, facts) in enumerate(
                    zip(family, self.__m_judged(judge, family), strict=True)
                ):
                    mark = rule.m_rate({**facts, **Population_Size(genome)})
                    best.append((mark, first + number, genome, limits[number]))
                best = sorted(best, key=lambda entry: entry[:2], reverse=True)[:finalists]
            print(f"{min(first + size, len(plans))} versions tried", flush=True)
            family = [entry[2] for entry in best]
            left = max(0.0, 60.0 * minutes - (time.time() - began))
            for share, falling in ((self.FIRST, False), (1.0 - self.FIRST, True)):
                trained = Translator_Exercise(
                    self.__m_torch, family, teacher, train, judge.m_rule, left * share,
                    falling, lambda: self.__m_obey(began),
                )
                if trained is None:
                    return []
                family, steps = trained
                self.__m_steps += steps
                if not falling:
                    for genome, entry in zip(family, best, strict=True):
                        self.s_Cut(genome, entry[3])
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
