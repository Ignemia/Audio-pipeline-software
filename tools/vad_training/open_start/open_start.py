"""Lets large networks breed by what they can do, before their size counts."""

import math
from typing import Any

import numpy as np

from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.training_rating import TrainingRating


class OpenStart:
    """At the start of a NEAT round size, price and limits cost nothing for some generations. In
    as many generations after that the most they can cost rises evenly to all points. From then on
    they cost what the rule says.

    So good large networks have children with small ones before they have to be small themselves.
    Only breeding is free: the front runner is always the best one by the whole rule.
    """

    JUDGED: int = 8  # networks of a generation that are judged on the dev scenes

    @staticmethod
    def s_Most(generation: int, free: float) -> float:
        """Return the largest share of the points that a size may cost now; inf: no limit.

        generation counts from 0 in the round, free is how many of them cost nothing.
        """
        try:
            count = int(free)
            if generation < count:
                return 0.0
            return (generation - count + 1) / count if generation < 2 * count else math.inf
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Judged(
        losses: np.ndarray, members: list[Any], placed: list[int], rating: TrainingRating,
        most: float,
    ) -> list[int]:
        """Return who is judged on the dev scenes: the best, those that were pushed in, and while
        sizes do not cost all, also the best with their full cost.
        """
        try:
            order = [int(place) for place in np.argsort(losses)[: OpenStart.JUDGED]]
            order += [place for place, member in enumerate(members)
                      if member.key in placed and place not in order]
            if most < math.inf:
                cuts = np.array([rating.m_size_cut(**Population_Size(one)) for one in members])
                full = losses - np.minimum(cuts, most) + cuts
                order += [int(place) for place in np.argsort(full)[: OpenStart.JUDGED]
                          if place not in order]
            return order
        except Exception as exc:
            raise ValueError(f"the judged networks cannot be named: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Score(rating: TrainingRating, facts: dict[str, Any], most: float) -> float:
        """Return the rating of a network whose size costs at most this share of the points."""
        try:
            if most == math.inf:
                return rating.m_rate(facts)
            cut = min(most, rating.m_size_cut(*(facts.get(name) for name in rating.SIZE)))
            return rating.m_quality(facts) * max(rating.LEAST_LEFT, 1.0 - cut)
        except Exception as exc:
            raise ValueError(f"no score: {exc}") from exc
        finally:
            pass
