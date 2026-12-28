"""Finds weights and small corrections for a network that was drawn by hand."""

import pickle
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_neat_trainer.utils import (
    Formant_Band_Targets,
    Formant_Guided_Type,
    Formant_Write_Settings,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.pretrain_mutation import PretrainMutation
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating


class DesignPretrainer:
    """The five best networks of a generation stay and get fifty changed copies together.

    A network with another number of neurons only stays when it beats its parent on the same
    scenes. The score is simpler than that of a real training: few scenes, and neither size nor
    short openings count, but the time open on noise does. A plausible network is enough, because
    the NEAT run breeds it by force and judges its descendants fully. Whispers stay in: a network
    that takes them for silence has three times the error in a NEAT run, and its descendants would
    die out. The final choice is made on scenes that were never used before it, and near copies of
    a chosen network are passed over.
    """

    KEPT: int = 5
    CHILDREN: tuple[int, ...] = (16, 12, 9, 7, 6)
    SCENES: int = 256
    FINAL_SCENES: int = 512
    NEW_SCENES_EVERY: int = 10
    GROUP: int = 64
    DIFFERENT: float = 0.1  # of all weights, between two networks of the final five

    def __init__(self, store: FormantFeatureStore, rating: TrainingRating, seed: int = 0) -> None:
        """Bind the scenes and the user's rating, which is simplified."""
        try:
            self.__m_store: FormantFeatureStore = store
            self.__m_rating: TrainingRating = self.s_Simple(rating)
            self.__m_seed: int = seed
            self.__m_train: tuple[np.ndarray, ...] = ()
            self.__m_ends: tuple[float, float] = (0.0, 0.0)
            self.__m_judge: PopulationEvaluator | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize DesignPretrainer") from exc
        finally:
            pass

    @staticmethod
    def s_Simple(rating: TrainingRating) -> TrainingRating:
        """Return a copy of the rating without the cuts for size and short openings."""
        try:
            simple = TrainingRating()
            simple.m_from_dict(rating.m_to_dict())
            simple.m_opening_penalty = 0.0
            for name in (name for pair in simple.PENALTIES.values() for name in pair):
                setattr(simple, f"m_{name}", 0.0)
            return simple
        except Exception:
            raise
        finally:
            pass

    def m_get_errors(self) -> tuple[float, float]:
        """Return the errors of the design and of the best network on the final scenes."""
        try:
            return self.__m_ends
        except Exception as exc:
            return AppLog.s_Handled(exc, (0.0, 0.0))
        finally:
            pass

    def __m_load(self) -> bool:
        """Read the scenes and prepare the scoring."""
        try:
            loaded = self.__m_store.m_get("train")
            data = loaded.m_get_data()
            if loaded.m_is_err() or data is None:
                raise RuntimeError(loaded.m_get_message())
            self.__m_train = (data[0], data[1], Formant_Band_Targets(data[2]))
            flat = self.__m_train[0].reshape(-1, K.BAND_COUNT)
            mean, std = flat.mean(axis=0), flat.std(axis=0) + 1e-3
            self.__m_judge = PopulationEvaluator(mean, std, rating=self.__m_rating)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_errors(self, networks: list[Any], scenes: np.ndarray) -> np.ndarray:
        """Return the error of every network by the rating."""
        try:
            if self.__m_judge is None:
                raise RuntimeError("no scenes were loaded")
            batch, errors = [part[scenes] for part in self.__m_train], []
            for first in range(0, len(networks), self.GROUP):
                if not self.__m_judge.m_compile(networks[first : first + self.GROUP]):
                    raise RuntimeError("a network could not be read")
                errors.append(self.__m_judge.m_evaluate(batch[0], batch[1], batch[2]))
            return np.concatenate(errors)
        except Exception:
            raise
        finally:
            pass

    def m_run(
        self, design: Any, generations: int, folder: Path,
        on_step: Callable[[int, float, float], bool],
    ) -> list[Any]:
        """Return the five best networks, best first, each with its error (as fitness).

        on_step gets the generation and the errors of the leader and of the design, both on the
        scenes of this generation; it returns False to cancel, then nothing is returned.
        """
        try:
            random.seed(self.__m_seed)
            dice = np.random.default_rng(self.__m_seed)
            self.__m_load()
            mixed = dice.permutation(self.__m_train[0].shape[0])
            count = min(self.FINAL_SCENES, mixed.shape[0] // 4)
            final, others = mixed[:count], mixed[count:]
            mutation = PretrainMutation(design, self.__m_genes(folder))
            base = self.s_Copy(design)
            leaders, archive, scenes = [base], {LikedNetwork.s_Mark(base): base}, final
            for generation in range(generations):
                if generation % self.NEW_SCENES_EVERY == 0:
                    scenes = dice.choice(others, min(self.SCENES, len(others)), replace=False)
                    archive.update({LikedNetwork.s_Mark(one): one for one in leaders})
                leaders, best, start = self.__m_step(
                    leaders, base, mutation, scenes, generation / max(1, generations - 1)
                )
                if not on_step(generation + 1, best, start):
                    return []
            archive.update({LikedNetwork.s_Mark(one): one for one in leaders})
            found = list(archive.values())
            errors = self.__m_errors(found, final)  # the design itself is the first one
            self.__m_ends = (float(errors[0]), float(errors.min()))
            for one, error in zip(found, errors, strict=True):
                one.fitness = -float(error)
            better = [found[i] for i in np.argsort(errors, kind="stable") if errors[i] <= errors[0]]
            return self.__m_choose(better, [found[i] for i in np.argsort(errors, kind="stable")])
        except Exception as exc:
            raise RuntimeError(f"pretraining failed: {exc}") from exc
        finally:
            pass

    def __m_choose(self, better: list[Any], every: list[Any]) -> list[Any]:
        """Return five networks: different ones that beat the design first, then the next best."""
        try:
            chosen: list[Any] = []
            for one in better:
                if len(chosen) < self.KEPT and all(
                    self.s_Difference(one, other) >= self.DIFFERENT for other in chosen
                ):
                    chosen.append(one)
            rest = [one for one in every if all(one is not other for other in chosen)]
            chosen += rest[: self.KEPT - len(chosen)]
            return sorted(chosen, key=lambda one: next(
                place for place, other in enumerate(every) if other is one
            ))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Difference(one: Any, other: Any) -> float:
        """Return the changed weight between two networks as a share of all their weight."""
        try:
            first, second = (
                {(ends, place): strength for ends, link in genome.connections.items()
                 if link.enabled
                 for place, strength in enumerate((link.weight, *GeneGates.s_Of(link)))}
                for genome in (one, other)
            )
            changed = sum(
                abs(first.get(ends, 0.0) - second.get(ends, 0.0)) for ends in {*first, *second}
            )
            total = sum(map(abs, first.values())) + sum(map(abs, second.values()))
            return 2.0 * changed / max(1e-9, total)
        except Exception:
            raise
        finally:
            pass

    def __m_step(
        self, leaders: list[Any], base: Any, mutation: PretrainMutation, scenes: np.ndarray,
        progress: float,
    ) -> tuple[list[Any], float, float]:
        """One generation: change, score, keep the best; also returns the two errors to show."""
        try:
            family, parents = [base, *leaders], [-1] * (1 + len(leaders))
            total = sum(self.CHILDREN)
            for number in range(total):
                place = 0
                if len(leaders) == self.KEPT:  # the first ones get more children
                    place = int(np.searchsorted(np.cumsum(self.CHILDREN), number, side="right"))
                else:
                    place = number % len(leaders)
                child = self.s_Copy(leaders[place])
                parents.append(1 + place if mutation.m_apply(child, progress) else -1)
                family.append(child)
            errors = self.__m_errors(family, scenes)
            for index, parent in enumerate(parents):
                if parent >= 0 and errors[index] >= errors[parent]:
                    errors[index] = np.inf  # another number of neurons has to earn its place
            chosen: dict[str, Any] = {}
            for index in np.argsort(errors, kind="stable"):
                if len(chosen) < self.KEPT and np.isfinite(errors[index]):
                    chosen.setdefault(LikedNetwork.s_Mark(family[index]), family[index])
            return list(chosen.values()), float(errors.min()), float(errors[0])
        except Exception:
            raise
        finally:
            pass

    def __m_genes(self, folder: Path) -> Any:
        """Return neat-python's genome settings, ready for new neurons and links."""
        try:
            neat = TorchModuleHost().m_require("neat")
            genomes = TorchModuleHost().m_require("tools.vad_training.formant_genome")
            config = neat.Config(
                genomes.FormantGenome, Formant_Guided_Type(), neat.DefaultSpeciesSet,
                neat.DefaultStagnation, str(Formant_Write_Settings(folder / "neat.cfg", 20)),
            )
            neat.Population(config)  # it creates the numbering of links
            return config.genome_config
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Copy(genome: Any) -> Any:
        """Return an independent copy (much faster than copy.deepcopy)."""
        try:
            return pickle.loads(pickle.dumps(genome))
        except Exception:
            raise
        finally:
            pass
