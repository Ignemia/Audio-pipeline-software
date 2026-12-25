"""Ranking and random networks, scoped to HybridBreeder and HybridTrainer."""

import copy
import random
from collections.abc import Callable
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure

NEARLY: float = 0.02  # networks that differ by less count as equal, then the smaller one wins


def Hybrid_Ranked(family: list[Any]) -> list[Any]:
    """Return the networks, best first; among nearly equal ones the one with fewer links first."""
    try:
        left, ranked = sorted(family, key=lambda genome: -genome.fitness), []
        while left:
            limit = left[0].fitness - NEARLY * abs(left[0].fitness)
            equal = [genome for genome in left if genome.fitness >= limit]
            ranked += sorted(equal, key=lambda genome: Population_Size(genome)["links"])
            left = left[len(equal) :]
        return ranked
    except Exception as exc:
        raise ValueError(f"networks cannot be ranked: {exc}") from exc
    finally:
        pass


def Hybrid_Choose(losses: list[float], networks: list[Any]) -> int:
    """Return the place of the smallest network whose error is nearly the lowest one."""
    try:
        limit = min(losses) + NEARLY * abs(min(losses))
        near = [place for place, loss in enumerate(losses) if loss <= limit]
        return min(near, key=lambda place: Population_Size(networks[place])["links"])
    except Exception as exc:
        raise ValueError(f"no network can be chosen: {exc}") from exc
    finally:
        pass


def Hybrid_Scores(
    rating: TrainingRating, sizes: list[dict[str, int]], answers: Any, scenes: tuple[Any, ...]
) -> list[float]:
    """Return each network's final score: with its error it decides how its children change."""
    try:
        labels, targets = (part.cpu().numpy() for part in scenes[1:])
        return [
            rating.m_rate({**Rating_Measure(outputs, labels, targets, rating), **size})
            if np.isfinite(outputs).all() else 0.0
            for outputs, size in zip(answers.float().cpu().numpy(), sizes, strict=True)
        ]
    except Exception as exc:
        raise ValueError(f"networks cannot be scored: {exc}") from exc
    finally:
        pass


def Hybrid_Gap(
    rating: TrainingRating, sizes: list[dict[str, int]], answers: Any, scenes: tuple[Any, ...],
    errors: list[float],
) -> list[float]:
    """Return what networks are compared by: with goals what is missing to the most points."""
    try:
        if not rating.m_has_goals():
            return errors
        return [1.0 - score for score in Hybrid_Scores(rating, sizes, answers, scenes)]
    except Exception:
        raise
    finally:
        pass


def Hybrid_Random_Network(
    pattern: Any, new_key: Callable[[], int], dice: random.Random
) -> Any:
    """Return a small network like NEAT's own first ones: every band to neurons and outputs.

    pattern only lends its genes; formants 4 and 5 and their bands start switched off. When it has
    only the output that opens, so has the new one, and it hears all bands.
    """
    try:
        genome = copy.deepcopy(pattern)
        link = GeneGates.s_Plain(copy.deepcopy(next(iter(genome.connections.values()))))
        node = GeneGates.s_Plain(copy.deepcopy(genome.nodes[0]))
        single = {ends[1] for ends in genome.connections if ends[1] < N.OUTPUT_COUNT} == {N.OPEN}
        outputs = range(1 if single else N.BAND_FIRST + 2 * K.HIGH_FORMANT_FIRST)
        count = dice.randint(K.NEAT_HIDDEN_LEAST, K.NEAT_HIDDEN_MOST)
        hidden = [new_key() for _ in range(count)]
        genome.nodes, genome.connections, genome.fitness = {}, {}, None
        genome.layer_plan = dict.fromkeys(hidden, 0)
        for key in (*range(N.OUTPUT_COUNT), *hidden):
            fresh = copy.deepcopy(node)
            fresh.key, fresh.bias = key, dice.gauss(0.0, 0.5)
            fresh.time_constant = min(60.0, max(1.0, dice.gauss(3.0, 2.0)))
            genome.nodes[key] = fresh
        first = -NetworkShape.s_Inputs() if single else K.HIGH_BAND_COUNT - N.INPUT_COUNT
        bands = range(first, 0)
        pairs = [(source, target) for source in bands for target in (*hidden, *outputs)]
        for ends in pairs + [(source, target) for source in hidden for target in outputs]:
            fresh = copy.deepcopy(link)
            fresh.key, fresh.enabled, fresh.weight = ends, True, dice.gauss(0.0, 0.5)
            genome.connections[ends] = fresh
        return genome
    except Exception as exc:
        raise ValueError(f"no random network: {exc}") from exc
    finally:
        pass
