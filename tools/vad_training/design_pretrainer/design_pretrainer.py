"""Finds weights and small corrections for a network that was drawn by hand."""

import pickle
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_neat_trainer.utils import (
    Formant_Band_Targets,
    Formant_Guided_Type,
    Formant_Write_Settings,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.pretrain_mutation import PretrainMutation
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Average_Voice, Rating_Measure


class DesignPretrainer:
    """The five best networks of a generation stay and get fifty changed copies together.

    A network with another number of neurons only stays when it beats its parent on the same
    scenes. Whispered scenes are rare, so every set holds a fixed share of them: otherwise luck
    would decide. The error is that of a NEAT run plus the rating's own speech score and whisper
    count, because the first alone can fall while the rating gets worse. The final choice is made
    on scenes that were never used before it, and near copies of a chosen network are passed over.
    """

    KEPT: int = 5
    CHILDREN: tuple[int, ...] = (16, 12, 9, 7, 6)
    SCENES: int = 512
    FINAL_SCENES: int = 1024
    WHISPERS: float = 0.15
    NEW_SCENES_EVERY: int = 10
    GROUP: int = 64
    DIFFERENT: float = 0.1  # of all weights, between two networks of the final five

    def __init__(self, store: FormantFeatureStore, rating: TrainingRating, seed: int = 0) -> None:
        """Bind the scenes and the rule that decides what is good."""
        try:
            self.__m_store: FormantFeatureStore = store
            self.__m_rating: TrainingRating = rating
            self.__m_seed: int = seed
            self.__m_train: tuple[np.ndarray, ...] = ()
            self.__m_dev: tuple[np.ndarray, ...] = ()
            self.__m_final: np.ndarray = np.zeros(0, int)
            self.__m_judge: PopulationEvaluator | None = None
            self.__m_pools: tuple[np.ndarray, np.ndarray] = (np.zeros(0, int), np.zeros(0, int))
        except Exception as exc:
            raise RuntimeError("Failed to initialize DesignPretrainer") from exc
        finally:
            pass

    def __m_load(self) -> bool:
        """Read the scenes and prepare the scoring."""
        try:
            for split in ("train", "dev"):
                loaded = self.__m_store.m_get(split)
                data = loaded.m_get_data()
                if loaded.m_is_err() or data is None:
                    raise RuntimeError(loaded.m_get_message())
                scenes = (data[0], data[1], Formant_Band_Targets(data[2]))
                if split == "train":
                    self.__m_train = scenes
                else:
                    self.__m_dev = scenes
            flat = self.__m_train[0].reshape(-1, K.BAND_COUNT)
            mean, std = flat.mean(axis=0), flat.std(axis=0) + 1e-3
            self.__m_rating.m_floor = Rating_Average_Voice(self.__m_train[2], *self.__m_dev[1:])
            self.__m_judge = PopulationEvaluator(mean, std, rating=self.__m_rating)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_draw(self, dice: np.random.Generator, count: int) -> np.ndarray:
        """Return scenes with the fixed share of whispers."""
        try:
            whispers, others = self.__m_pools
            some = min(whispers.shape[0] // 2, round(self.WHISPERS * count))
            rest = min(others.shape[0], count - some)
            return np.concatenate([
                dice.choice(whispers, some, replace=False), dice.choice(others, rest, replace=False)
            ])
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
                errors.append(self.__m_judge.m_evaluate(*batch, by_rating=True))
            return np.concatenate(errors)
        except Exception:
            raise
        finally:
            pass

    def m_facts(self, network: Any, final: bool = True) -> dict[str, Any]:
        """Return the measurements of a network with its rating, after a run.

        final: on the scenes of the final choice; else on the few development scenes, where a
        single dropped whisper moves the rating by several points.
        """
        try:
            if self.__m_judge is None:
                raise RuntimeError("no scenes were loaded")
            self.__m_judge.m_compile([network])
            scenes = self.__m_dev
            if final:
                scenes = tuple(part[self.__m_final] for part in self.__m_train)
            facts = Rating_Measure(self.__m_judge.m_outputs(scenes[0])[0], scenes[1], scenes[2])
            facts.update(Population_Size(network), floor=self.__m_rating.m_floor)
            facts["rating"] = self.__m_rating.m_rate(facts)
            return facts
        except Exception:
            raise
        finally:
            pass

    def m_run(
        self, design: Any, generations: int, folder: Path,
        on_step: Callable[[int, float, float], bool],
    ) -> list[Any]:
        """Return the five best networks, best first; empty when on_step ended it.

        on_step gets the generation and the errors of the leader and of the design, both on the
        scenes of this generation; it returns False to cancel.
        """
        try:
            random.seed(self.__m_seed)
            dice = np.random.default_rng(self.__m_seed)
            self.__m_load()
            speech = self.__m_train[1].any(axis=1)
            whispered = speech & ~np.isfinite(self.__m_train[2]).any(axis=1)
            self.__m_pools = (np.flatnonzero(whispered), np.flatnonzero(~whispered))
            final = self.__m_draw(dice, min(self.FINAL_SCENES, len(speech) // 4))
            self.__m_final = final
            fresh = [np.setdiff1d(pool, final) for pool in self.__m_pools]
            self.__m_pools = (fresh[0], fresh[1])
            mutation = PretrainMutation(design, self.__m_genes(folder))
            base = self.s_Copy(design)
            leaders, archive, scenes = [base], {LikedNetwork.s_Mark(base): base}, final
            for generation in range(generations):
                if generation % self.NEW_SCENES_EVERY == 0:
                    scenes = self.__m_draw(dice, self.SCENES)
                    archive.update({LikedNetwork.s_Mark(one): one for one in leaders})
                leaders, best, start = self.__m_step(
                    leaders, base, mutation, scenes, generation / max(1, generations - 1)
                )
                if not on_step(generation + 1, best, start):
                    return []
            archive.update({LikedNetwork.s_Mark(one): one for one in leaders})
            found = list(archive.values())
            errors = self.__m_errors(found, final)  # the design itself is the first one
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
                {ends: link.weight for ends, link in genome.connections.items() if link.enabled}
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
