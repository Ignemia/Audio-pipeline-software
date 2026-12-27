"""The errors of a whole NEAT generation, with and without what the sizes cost."""

from typing import Any

import numpy as np

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_neat_trainer.utils import Formant_Errors
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.training_rating import TrainingRating


class GenerationErrors:
    """Batches have sounds of their own and one may be harder than another, so their errors are
    made comparable. Sizes are left out of that: what they cost says nothing about the sounds.
    """

    def __init__(self, rating: TrainingRating, evaluator: PopulationEvaluator) -> None:
        """Bind the rule and who tests the networks; the errors come with m_test."""
        try:
            self.__m_rating: TrainingRating = rating
            self.__m_evaluator: PopulationEvaluator = evaluator
            self.m_plain: np.ndarray = np.zeros(0)  # without costs for the size
            self.m_whole: np.ndarray = np.zeros(0)
            self.m_best: list[float] = []  # the lowest whole error of every batch, as measured
        except Exception as exc:
            raise RuntimeError("Failed to initialize GenerationErrors") from exc
        finally:
            pass

    def m_test(
        self, members: list[Any], groups: list[np.ndarray], batches: list[Any],
        link: EvolutionRunFolder | None = None,
    ) -> bool:
        """Test every group of networks on its batch."""
        try:
            cuts = np.array([self.__m_rating.m_size_cut(**Population_Size(one))
                             for one in members])
            errors = Formant_Errors(self.__m_evaluator, members, groups, batches, link, cuts)
            self.m_best = [round(float((errors + cuts)[group].min()), 4) for group in groups]
            middles = [float(np.median(errors[group])) for group in groups]
            for group, middle in zip(groups, middles, strict=True):
                errors[group] += float(np.mean(middles)) - middle
            self.m_plain, self.m_whole = errors, errors + cuts
            return True
        except Exception as exc:
            raise RuntimeError(f"the generation cannot be tested: {exc}") from exc
        finally:
            pass
