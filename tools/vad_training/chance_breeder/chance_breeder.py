"""Gives every network a chance to breed, and better ones a larger one."""

import math
import random
from typing import Any

import numpy as np


class ChanceBreeder:
    """The chance grows with a power of the score, and the power follows from how far the scores
    of the generation lie apart: a network that is one spread (standard deviation) better than an
    average one breeds ADVANTAGE times as often, whatever the scores are.

    At 1500 +- 1250 points that is about the square: twice the points, 4.9 times the chance. At
    2500 +- 500 it is nearly the eighth power, so that small differences still count.
    """

    ADVANTAGE: str = "breed_advantage"  # on neat's reproduction settings
    POINTS: str = "breed_points"  # there: the error is what is missing to all points
    WORTH: str = "breed_worth"  # on a network: its score, when that does not follow from fitness
    TRAITS: str = "traits"  # there: a TraitPool, which children go through
    STANDARD: float = 4.0
    LEAST: float = 0.01  # of the best score: also the worst network can breed
    SAME: float = 1e-9  # spread by the mean; with less all are alike

    @staticmethod
    def s_Scores(fitness: Any, points: bool) -> np.ndarray:
        """Return scores above 0 from fitness, which is minus the error of a network."""
        try:
            errors = -np.asarray(fitness, dtype=np.float64)
            scores = 1.0 - errors if points else np.exp(-np.clip(errors, 0.0, None))
            best = max(float(scores.max(initial=0.0)), math.ulp(1.0))
            return np.clip(scores, ChanceBreeder.LEAST * best, None)
        except Exception as exc:
            raise ValueError(f"no scores: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Power(scores: np.ndarray, advantage: float) -> float:
        """Return the power of the score that the chance grows with."""
        try:
            spread = float(scores.std() / scores.mean())
            if spread < ChanceBreeder.SAME or advantage <= 1.0:
                return 0.0
            return math.log(advantage) / math.log1p(spread)
        except Exception as exc:
            raise ValueError(f"no power: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Chances(scores: np.ndarray, advantage: float) -> np.ndarray:
        """Return the chance of every network to be the next parent; together they are 1."""
        try:
            power = ChanceBreeder.s_Power(scores, advantage)
            weights = np.exp(power * np.log(scores / scores.max()))
            return np.asarray(weights / weights.sum())
        except Exception as exc:
            raise ValueError(f"no chances: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Edges(members: list[Any], advantage: float, points: bool) -> np.ndarray:
        """Return the chances of networks added up, so a random number from 0 to 1 finds one."""
        try:
            known = [getattr(one, ChanceBreeder.WORTH, None) for one in members]
            fitness = [one.fitness for one in members]
            scores = ChanceBreeder.s_Scores(fitness, points) if None in known else (
                ChanceBreeder.s_Scores(np.array(known) - 1.0, True))
            return np.cumsum(ChanceBreeder.s_Chances(scores, advantage))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Pairs(members: list[Any], count: int, advantage: float, points: bool) -> list[Any]:
        """Return so many pairs of parents, both from the whole population."""
        try:
            members = [one for one in members if one.connections] or members  # an empty one cannot
            edges = ChanceBreeder.s_Edges(members, advantage, points)
            drawn = np.searchsorted(edges, [random.random() * edges[-1] for _ in range(2 * count)])
            drawn = np.minimum(drawn, len(members) - 1)
            return [(members[one], members[two])
                    for one, two in zip(drawn[::2], drawn[1::2], strict=True)]
        except Exception as exc:
            raise ValueError(f"no parents: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Breed(
        breeding: Any, config: Any, species: Any, count: int, generation: int
    ) -> dict[int, Any]:
        """Return the next population: the best of every species unchanged, all others children.

        breeding is neat's reproduction. Species that have not improved for long are dropped, but
        the best ones stay, as neat does it. Without any species it returns nothing.
        """
        try:
            rules, genes = breeding.reproduction_config, config.genome_config
            genes.innovation_tracker = breeding.innovation_tracker
            breeding.innovation_tracker.reset_generation()
            members, kept, left = [], {}, {}
            for key, group, stagnant in breeding.stagnation.update(species, generation):
                if stagnant:
                    breeding.reporters.species_stagnant(key, group)
                    continue
                ranked = sorted(group.members.values(), key=lambda one: (
                    getattr(one, ChanceBreeder.WORTH, one.fitness), one.key), reverse=True)
                members += ranked
                kept.update({one.key: one for one in ranked[: rules.elitism]})
                group.members, left[key] = {}, group
            species.species = left
            if not members:
                return {}
            traits = getattr(rules, ChanceBreeder.TRAITS, None)
            passing = None if traits is None else traits.m_breeder(genes)
            for first, second in ChanceBreeder.s_Pairs(
                members, max(0, count - len(kept)),
                float(getattr(rules, ChanceBreeder.ADVANTAGE, ChanceBreeder.STANDARD)),
                bool(getattr(rules, ChanceBreeder.POINTS, False)),
            ):
                key = next(breeding.genome_indexer)
                child = config.genome_type(key)
                child.configure_crossover(first, second, genes)
                if passing is not None:
                    passing.m_pass(child, first, second)
                child.mutate(genes)
                kept[key] = child
                breeding.ancestors[key] = (first.key, second.key)
            return kept
        except Exception as exc:
            raise RuntimeError(f"no next population: {exc}") from exc
        finally:
            pass
