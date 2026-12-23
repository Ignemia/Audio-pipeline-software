"""How a designed network may change while it is pretrained."""

import itertools
import math
import random
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.genome_editor import GenomeEditor


class PretrainMutation:
    """Values and links change freely, neurons hardly ever: the design was made with intent.

    The first steps are large and also turn signs, because the weights of a design are only
    placeholders. New links get negative numbers and new neurons numbers of hand-made ones, so a
    NEAT run treats the result like any other design.
    """

    NEURON_CHANCE: float = 0.02
    NEURONS_MOST: int = 2
    LINK_CHANCE: float = 0.33
    GATE_CHANCE: float = 0.12
    LINK_SHARE: float = 0.1
    VALUE_CHANCE: float = 0.95
    FIRST_STEP: float = 1.0
    LAST_STEP: float = 0.08
    LEAST_SIZE: float = 0.3  # weights near zero move as if they were this large

    def __init__(self, design: Any, settings: Any) -> None:
        """Bind the design and neat-python's genome settings (with an innovation tracker)."""
        try:
            self.__m_neurons: int = len(design.nodes)
            self.__m_settings: Any = settings
            first = max(GenomeEditor.NEW_NODE_FIRST, *(key + 1 for key in design.nodes))
            settings.node_indexer = itertools.count(first)
            links = design.connections.values()
            self.__m_next_link: int = min([0, *(link.innovation for link in links)]) - 1
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PretrainMutation: {exc}") from exc
        finally:
            pass

    def m_apply(self, genome: Any, progress: float) -> bool:
        """Change a copy; progress runs from 0 to 1. True when the number of neurons changed."""
        try:
            before, known = len(genome.nodes), set(genome.connections)
            if random.random() < self.NEURON_CHANCE:
                self.__m_change_neurons(genome)
            if random.random() < self.LINK_CHANCE:
                self.__m_change_links(genome)
            genome.m_change_gates(self.GATE_CHANCE)
            if random.random() < self.VALUE_CHANCE or set(genome.connections) == known:
                self.__m_change_values(genome, progress)
            for ends in set(genome.connections) - known:
                genome.connections[ends].innovation = self.__m_next_link
                self.__m_next_link -= 1
            genome.fitness = None
            return len(genome.nodes) != before
        except Exception as exc:
            raise ValueError(f"design cannot be changed: {exc}") from exc
        finally:
            pass

    def __m_change_neurons(self, genome: Any) -> bool:
        """Add or remove one neuron, never more than two away from the design."""
        try:
            extra = len(genome.nodes) - self.__m_neurons
            ways = [way for way in (-1, 1) if abs(extra + way) <= self.NEURONS_MOST]
            if random.choice(ways) > 0:
                genome.mutate_add_node(self.__m_settings)
                return True
            hidden = [key for key in genome.nodes if key >= N.OUTPUT_COUNT]
            gone = random.choice(hidden) if len(hidden) > 1 else None
            left = {ends for ends in genome.connections if gone not in ends}
            if gone is None or not self.s_Driven(genome) <= {ends[1] for ends in left}:
                return False
            for ends in set(genome.connections) - left:
                del genome.connections[ends]
            del genome.nodes[gone]
            plan = getattr(genome, "layer_plan", None) or {}
            genome.layer_plan = {key: place for key, place in plan.items() if key != gone}
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Driven(genome: Any) -> set[int]:
        """Return the outputs that hear something."""
        try:
            return {ends[1] for ends, link in genome.connections.items()
                    if ends[1] < N.OUTPUT_COUNT and link.enabled}
        except Exception:
            raise
        finally:
            pass

    def __m_change_links(self, genome: Any) -> bool:
        """Add links, remove them, or switch them on and off; outputs in use keep one."""
        try:
            links, way = genome.connections, random.random()
            for _ in range(random.randint(1, max(1, round(self.LINK_SHARE * len(links))))):
                if way < 0.45:
                    genome.mutate_add_connection(self.__m_settings)
                    continue
                ends = random.choice(sorted(links))
                hears = sum(link.enabled for known, link in links.items() if known[1] == ends[1])
                if links[ends].enabled and hears < 2:
                    continue
                if way < 0.8:
                    del links[ends]
                else:
                    links[ends].enabled = not links[ends].enabled
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_change_values(self, genome: Any, progress: float) -> bool:
        """Move a part of the weights, biases and memories; early steps are larger."""
        try:
            progress = min(1.0, max(0.0, progress))
            step = self.FIRST_STEP * (self.LAST_STEP / self.FIRST_STEP) ** progress
            share, limit = random.uniform(0.05, 0.5), GenomeEditor.WEIGHT_LIMIT
            links = [link for _, link in sorted(genome.connections.items()) if link.enabled]
            for link in random.sample(links, max(1, round(share * len(links)))) if links else []:
                size = max(self.LEAST_SIZE, abs(link.weight))
                if random.random() < 0.1 * (1.0 - progress):
                    link.weight = -link.weight
                moved = link.weight + random.gauss(0.0, step) * size
                link.weight = max(-limit, min(limit, moved))
                GeneGates.s_Change(link, lambda value: max(-limit, min(limit, value + random.gauss(
                    0.0, step) * max(self.LEAST_SIZE, abs(value)))))
            for _, node in sorted(genome.nodes.items()):
                if random.random() >= share / 2.0:
                    continue
                moved = node.bias + random.gauss(0.0, step) * max(self.LEAST_SIZE, abs(node.bias))
                node.bias = max(-GenomeEditor.BIAS_LIMIT, min(GenomeEditor.BIAS_LIMIT, moved))
                if GeneGates.s_Bias(node) != GeneGates.OPEN:
                    node.reset_bias += random.gauss(0.0, step)
                memory = node.time_constant * math.exp(random.gauss(0.0, 0.5 * step))
                node.time_constant = max(1.0, min(GenomeEditor.MEMORY_LIMIT, memory))
            return True
        except Exception:
            raise
        finally:
            pass
