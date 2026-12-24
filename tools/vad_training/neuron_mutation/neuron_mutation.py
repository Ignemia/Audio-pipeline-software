"""Adds neurons with some of the possible links to a network, and takes weak ones away."""

import copy
import random
from collections.abc import Callable
from typing import Any

from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.network_simplifier import NetworkSimplifier


class NeuronMutation:
    """New neurons hear and feed only a share of what they could: dense, not fully connected."""

    WHISPER: float = 0.01
    STRENGTH: float = 0.15
    AT_ONCE: int = 3  # neurons that are removed at once at least, when there are many
    WEAKEST: float = 0.25

    def __init__(self, dice: random.Random, new_key: Callable[[], int]) -> None:
        """Bind the chance and the numbering of new neurons."""
        try:
            self.__m_dice: random.Random = dice
            self.__m_new_key: Callable[[], int] = new_key
        except Exception as exc:
            raise RuntimeError("Failed to initialize NeuronMutation") from exc
        finally:
            pass

    def m_link(self, genome: Any, source: int, target: int, strength: float) -> bool:
        """Add a weak random link; its number is given later."""
        try:
            link = GeneGates.s_Plain(copy.copy(next(iter(genome.connections.values()))))
            link.key, link.enabled = (source, target), True
            link.weight = self.__m_dice.gauss(0.0, strength)
            genome.connections[(source, target)] = link
            return True
        except Exception:
            raise
        finally:
            pass

    def m_add(self, genome: Any, most: int, share: float, out: float = WHISPER) -> bool:
        """Put 1 to most new neurons into one layer; share of the possible links, 0 to 1.

        out is the strength of their links to later neurons and outputs.
        """
        try:
            layers = genome.layer_plan
            place = self.__m_dice.choice(sorted(set(layers.values())) or [0])
            before = [key for key, depth in layers.items() if depth == place - 1]
            after = [key for key, depth in layers.items() if depth == place + 1]
            after += LayerDepthBuilder.s_Driven(genome)
            heard = [*LayerDepthBuilder.s_Bands(genome), *before]
            for _ in range(self.__m_dice.randint(1, max(1, most))):
                node, key = GeneGates.s_Plain(copy.copy(genome.nodes[0])), self.__m_new_key()
                node.key, node.bias = key, 0.0
                node.time_constant = 10.0 ** self.__m_dice.random()
                genome.nodes[key], layers[key] = node, place
                for source in (*self.__m_some(heard, share), key):
                    self.m_link(genome, source, key, self.STRENGTH)
                for target in self.__m_some(after, share):
                    self.m_link(genome, key, target, out)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_remove(self, genome: Any) -> bool:
        """Remove some of the neurons that others listen to least; one always stays."""
        try:
            influence = dict.fromkeys(genome.layer_plan, 0.0)
            for (source, target), link in genome.connections.items():
                if source in influence and source != target and link.enabled:
                    influence[source] += abs(link.weight)
            ranked = sorted(influence, key=influence.__getitem__)
            weak = ranked[: max(1, round(self.WEAKEST * len(ranked)))]
            most = max(self.AT_ONCE, round(self.WEAKEST * len(ranked) / 2))
            count = min(self.__m_dice.randint(1, most), len(ranked) - 1, len(weak))
            gone = set(self.__m_dice.sample(weak, max(0, count)))
            return bool(gone) and NetworkSimplifier.s_Drop(genome, gone)
        except Exception:
            raise
        finally:
            pass

    def __m_some(self, places: list[int], share: float) -> list[int]:
        """Return a random share of the places, at least one when there are any."""
        try:
            count = min(len(places), max(1, round(share * len(places))))
            return self.__m_dice.sample(places, count)
        except Exception:
            raise
        finally:
            pass
