"""Builds a runner's dominant traits into the starting population of a new training."""

import copy
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.answer_wiring import AnswerWiring
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.trait import Trait
from tools.vad_training.trait_reader import TraitReader
from tools.vad_training.trait_store import TraitStore


class TraitInjector:
    """A trait is built with the strengths that it had in the best network with it. A trait that
    leads into a trait neuron goes into that neuron of the network that gets it.
    """

    def __init__(
        self, new_key: Callable[[Any], int], number: Callable[[int, int], int]
    ) -> None:
        """Bind who numbers new neurons and links."""
        try:
            self.__m_new_key: Callable[[Any], int] = new_key
            self.__m_number: Callable[[int, int], int] = number
        except Exception as exc:
            raise RuntimeError("Failed to initialize TraitInjector") from exc
        finally:
            pass

    @staticmethod
    def s_Begin(
        members: list[Any], config: Any, settings: TrainingSettings, folder: Path,
        generation: int,
    ) -> float:
        """Make a NEAT generation ready to be judged; returns what the jobs count.

        The first generation of a training gets its trait neurons, then the runner's traits.
        """
        try:
            weight = AnswerWiring.s_Prepare(members, config, settings, folder, generation)
            if generation == 0:
                TraitInjector.s_Start(members, config, settings, folder)
            return weight
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Start(
        members: list[Any], config: Any, settings: TrainingSettings, folder: Path
    ) -> int:
        """Give a random share of the networks each dominant trait; returns how often one was."""
        try:
            share = settings.m_get("trait_start") / 100.0
            if not share or not settings.m_get("trait_chance"):
                return 0
            injector, given = TraitInjector(
                config.get_new_node_key, config.innovation_tracker.get_innovation_number), 0
            traits = [one for one in TraitStore(folder, NetworkShape.s_Lookback()).m_load()
                      if one.m_effect > 0.0 and one.m_weights]
            for trait in traits:
                for member in random.sample(members, round(share * len(members))):
                    given += injector.m_give(member, trait)
            if traits:
                print(f"{len(traits)} known traits were built into {given} places of the new "
                      "networks", flush=True)
            return given
        except Exception as exc:  # a training works without them
            AppLog.s_Failed(exc, "no traits were built in")
            return 0
        finally:
            pass

    def m_give(self, genome: Any, trait: Trait) -> bool:
        """Build a trait into a network; False when it has it or cannot take it."""
        try:
            goal = TraitReader.s_Goal(genome, trait.m_job)
            if goal is None or len(trait.m_weights) != len(trait.m_links):
                return False
            if TraitReader.s_Match(TraitReader.s_Graph(genome, goal), trait) is not None:
                return False
            model = next(iter(genome.connections.values()), None)
            if model is None:
                return False
            names: dict[int, int] = {}
            for number, (bias, memory, _) in enumerate(trait.m_nodes, 1):
                key = self.__m_new_key(genome.nodes)
                node = GeneGates.s_Plain(copy.deepcopy(genome.nodes[goal]))
                node.key, node.bias, node.time_constant = key, bias, memory
                genome.nodes[key], names[number] = node, key
            for (source, target, sign), weight in zip(
                    trait.m_links, trait.m_weights, strict=True):
                ends = (source if source < 0 else names[source],
                        names[target] if target else goal)
                self.__m_link(genome, model, ends, sign * weight)
            for number, key in names.items():
                if not any(source == number and target != number
                           for source, target, _ in trait.m_links):
                    self.__m_link(genome, model, (key, goal), trait.m_nodes[number - 1][2])
            return True
        except (KeyError, IndexError) as exc:
            raise ValueError(f"the trait cannot be built in: {exc}") from exc
        finally:
            pass

    def __m_link(self, genome: Any, model: Any, ends: tuple[int, int], weight: float) -> bool:
        """Add a link, or set the one there is."""
        try:
            if ends not in genome.connections:
                link = GeneGates.s_Plain(copy.deepcopy(model))
                link.key, link.innovation = ends, self.__m_number(*ends)
                genome.connections[ends] = link
            link = genome.connections[ends]
            link.weight, link.enabled = weight, True
            return True
        except Exception:
            raise
        finally:
            pass
