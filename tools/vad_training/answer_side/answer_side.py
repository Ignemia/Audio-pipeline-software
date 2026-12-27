"""One of the two populations of the experiment."""

import pickle
from pathlib import Path
from typing import Any

import numpy as np

from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.breeding_plan import BreedingPlan
from tools.vad_training.chip_population import ChipPopulation
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.first_population import FirstPopulation
from tools.vad_training.formant_neat_trainer.utils import (
    Formant_Apply_Settings,
    Formant_Guided_Type,
    Formant_Write_Settings,
)
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class AnswerSide:
    """With the three trait neurons, or a normal one. Both have the same rule, settings, scenes
    and kind of first networks. The jobs of the trait neurons bring points on top in breeding;
    what is compared are the points of the answer, which both get in the same way.
    """

    ANSWERS: str = "answers"
    PLAIN: str = "plain"
    SIDES: tuple[str, str] = (ANSWERS, PLAIN)
    JUDGED: int = 8  # networks of a generation that are judged on the fixed scenes

    def __init__(
        self, name: str, folder: Path, rule: TrainingRating, settings: TrainingSettings,
        first: FirstPopulation, jobs: float,
    ) -> None:
        """Make the first networks; jobs is what those of the trait neurons count, 0 to 1."""
        try:
            self.m_name: str = name
            self.m_best: dict[str, Any] = {}  # facts about the best network so far
            self.__m_genome: Any = None
            self.__m_folder: Path = Path(folder) / name
            self.__m_rule: TrainingRating = rule
            self.__m_settings: TrainingSettings = settings
            self.__m_jobs: float = jobs if name == self.ANSWERS else 0.0
            self.__m_folder.mkdir(parents=True, exist_ok=True)
            neat = TorchModuleHost().m_require("neat")
            kind = "answer_genome" if name == self.ANSWERS else "formant_genome"
            title = "AnswerGenome" if name == self.ANSWERS else "FormantGenome"
            maker = getattr(TorchModuleHost().m_require(f"tools.vad_training.{kind}"), title)
            path = Formant_Write_Settings(
                self.__m_folder / "neat.cfg", int(settings.m_get("population")))
            path.write_text(path.read_text(encoding="utf-8").replace(
                "[FormantGenome]", f"[{title}]"), encoding="utf-8")
            config = neat.Config(maker, Formant_Guided_Type(), neat.DefaultSpeciesSet,
                                 neat.DefaultStagnation, str(path))
            setattr(config.genome_config, FirstPopulation.PLACE, first)
            self.__m_living: Any = neat.Population(config)
            Formant_Apply_Settings(config, settings)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize AnswerSide: {exc}") from exc
        finally:
            pass

    def __m_rate(
        self, chip: ChipPopulation, members: list[Any]
    ) -> tuple[np.ndarray, np.ndarray, list[dict[str, float]]]:
        """Run networks on the scenes of the chip; returns the points as a share of all, what
        their sizes cost, and for each what it does.
        """
        try:
            chip.m_compile(members)
            counts, held = chip.m_count(), chip.m_held()
            own, others, noise = AnswerNeurons.s_Shares(counts[:, 0], held)
            points = np.asarray(self.__m_rule.m_goal_share(own, others, noise), dtype=np.float64)
            facts = [{"own": float(own[place]), "others": 1.0 - float(others[place]),
                      "noise": 1.0 - float(noise[place])} for place in range(len(members))]
            if self.m_name == self.ANSWERS:
                for unit, role in enumerate(AnswerNeurons.ROLES, 1):
                    for fact, job in zip(facts, AnswerNeurons.s_Job(
                            role, counts[:, unit], held), strict=True):
                        fact[f"job_{role}"] = float(job)
            cuts = np.array([self.__m_rule.m_size_cut(**Population_Size(one)) for one in members])
            return points, cuts, facts
        except Exception:
            raise
        finally:
            pass

    def m_test(self, chip: ChipPopulation) -> float:
        """Give every network its fitness on the scenes of this generation; returns the most
        points of one, as a share.
        """
        try:
            members = list(self.__m_living.population.values())
            points, cuts, facts = self.__m_rate(chip, members)
            jobs = np.array([sum(max(0.0, 2.0 * fact.get(f"job_{role}", 0.5) - 1.0)
                                 for role in AnswerNeurons.ROLES) for fact in facts])
            plain = 1.0 - (points + self.__m_jobs * jobs / len(AnswerNeurons.ROLES)) / (
                1.0 + self.__m_jobs)
            for member, error, cut in zip(members, plain, cuts, strict=True):
                member.fitness = -float(error + cut)
            BreedingPlan.s_Prepare(
                members, plain, self.__m_rule, self.__m_settings, self.__m_living.generation,
                self.__m_living.config.reproduction_config, self.__m_folder)
            return float(points.max())
        except Exception as exc:
            raise RuntimeError(f"{self.m_name} cannot be tested: {exc}") from exc
        finally:
            pass

    def m_judge(self, chip: ChipPopulation) -> dict[str, Any]:
        """Judge the best networks on the fixed scenes; returns the facts about the best so far."""
        try:
            members = sorted(self.__m_living.population.values(),
                             key=lambda one: -one.fitness)[: self.JUDGED]
            points, cuts, facts = self.__m_rate(chip, members)
            worth = points * np.maximum(self.__m_rule.LEAST_LEFT, 1.0 - cuts)
            place = int(np.argmax(worth))
            if not self.m_best or worth[place] > self.m_best["worth"]:
                size = Population_Size(members[place])
                price = self.__m_rule.m_extras.m_price
                self.__m_genome = members[place]
                self.m_best = {
                    **facts[place], "points": float(points[place]), "worth": float(worth[place]),
                    "neurons": size["neurons"], "links": size["links"],
                    "price": None if price is None else price.m_price(size["wiring"]),
                    "generation": int(self.__m_living.generation)}
                EvolutionRunFolder.s_Write(
                    self.__m_folder.with_suffix(".pkl"), pickle.dumps(self.__m_genome))
            return self.m_best
        except Exception as exc:
            raise RuntimeError(f"{self.m_name} cannot be judged: {exc}") from exc
        finally:
            pass

    def m_breed(self) -> int:
        """Make the next generation; returns its number."""
        try:
            living = self.__m_living
            living.population = living.reproduction.reproduce(
                living.config, living.species, living.config.pop_size, living.generation)
            if not living.population:
                raise ValueError("no species is left")
            living.species.speciate(living.config, living.population, living.generation)
            living.generation += 1
            return int(living.generation)
        except Exception as exc:
            raise RuntimeError(f"{self.m_name} cannot breed: {exc}") from exc
        finally:
            pass
