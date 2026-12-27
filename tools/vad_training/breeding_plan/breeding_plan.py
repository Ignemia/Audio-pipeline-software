"""Everything that a tested NEAT generation needs before it breeds."""

from pathlib import Path
from typing import Any

import numpy as np

from tools.vad_training.chance_breeder import ChanceBreeder
from tools.vad_training.mutation_drive import MutationDrive
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.quality_at_cost import QualityAtCost
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.trait_pool import TraitPool
from tools.vad_training.trait_store import TraitStore


class BreedingPlan:
    """What networks breed by, how strongly their children change, and which traits there are."""

    @staticmethod
    def s_Prepare(
        members: list[Any], plain: np.ndarray, rating: TrainingRating,
        settings: TrainingSettings, generation: int, rules: Any, folder: Path,
    ) -> int:
        """Mark the networks, which have their fitness; returns the number of known traits.

        plain are their errors without costs for the size, rules are neat's settings for breeding.
        """
        try:
            goals = rating.m_has_goals()
            rules.breed_points = goals
            QualityAtCost.s_Mark(members, plain, rating, QualityAtCost.s_Powers(
                generation, settings))
            MutationDrive(settings.m_get("strongest")).m_rank(
                members, [getattr(one, ChanceBreeder.WORTH, one.fitness) for one in members])
            pool = TraitPool.s_Of(rules)
            RunActivity.s_Say("searching for traits")  # its own stage, before breeding
            count = pool.m_look(
                members, ChanceBreeder.s_Scores(-plain, goals), settings, generation,
                TraitStore(folder, NetworkShape.s_Lookback()))
            pool.m_save(folder, generation, NetworkShape.s_Lookback())
            return count
        except Exception as exc:
            raise RuntimeError(f"the generation cannot breed: {exc}") from exc
        finally:
            pass
