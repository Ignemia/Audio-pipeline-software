"""Versions of a network with more or fewer hidden layers that behave nearly the same."""

import copy
import random
from collections.abc import Callable
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator.utils import Population_Node_Layers


class LayerDepthBuilder:
    """More layers: new ones listen to all bands and to the layer before, but start unheard.

    Fewer layers: neighbours become one, so links between them arrive one step of 20 ms later.
    Every version carries its layer plan, because layers do not follow from its links alone.
    """

    STRENGTH: float = 0.15
    WHISPER: float = 0.01
    MEMORY_STEPS: float = 10.0

    def __init__(
        self, neurons: int, seed: int, new_key: Callable[[], int] | None = None
    ) -> None:
        """Bind the size of new layers, and who numbers new neurons (default: the next number)."""
        try:
            self.__m_neurons: int = max(1, neurons)
            self.__m_dice: random.Random = random.Random(seed)
            self.__m_number: int = 0
            self.__m_new_key: Callable[[], int] | None = new_key
        except Exception as exc:
            raise RuntimeError("Failed to initialize LayerDepthBuilder") from exc
        finally:
            pass

    @staticmethod
    def s_Depth(genome: Any) -> int:
        """Return the number of hidden layers."""
        try:
            layers = Population_Node_Layers(genome, N.OUTPUT_COUNT)
            return len({depth for key, depth in layers.items() if key >= N.OUTPUT_COUNT})
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Driven(genome: Any) -> list[int]:
        """Return the outputs in use; those of a switched-off formant have no links."""
        try:
            return sorted({ends[1] for ends in genome.connections if ends[1] < N.OUTPUT_COUNT})
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Bands(genome: Any) -> range:
        """Return the input bands in use; the high ones belong to formants 4 and 5.

        A specialist, whose only output is the one that opens, hears all of them.
        """
        try:
            driven = LayerDepthBuilder.s_Driven(genome)
            high = driven == [N.OPEN] or max(driven, default=0) > 2 * K.HIGH_FORMANT_FIRST
            if high:
                return range(-NetworkShape.s_Inputs(), 0)
            return range(K.HIGH_BAND_COUNT - N.INPUT_COUNT, 0)
        except Exception:
            raise
        finally:
            pass

    def m_build(self, genome: Any, depth: int) -> Any:
        """Return a copy with this many hidden layers (at least 1)."""
        try:
            version = copy.deepcopy(genome)
            known = [link.innovation for link in version.connections.values()]
            self.__m_number = min(0, *known)
            layers = Population_Node_Layers(genome, N.OUTPUT_COUNT)
            hidden = {key: place for key, place in layers.items() if key >= N.OUTPUT_COUNT}
            ranks = {place: rank for rank, place in enumerate(sorted(set(hidden.values())))}
            now, wanted = len(ranks), max(1, depth)
            plan = {key: ranks[place] for key, place in hidden.items()}
            if now > wanted:
                plan = {key: rank * wanted // now for key, rank in plan.items()}
            before = [key for key, rank in plan.items() if rank == now - 1]
            for place in range(now, wanted):
                before = self.__m_append(version, before)
                plan.update(dict.fromkeys(before, place))
            version.layer_plan = plan
            return version
        except Exception as exc:
            raise ValueError(f"no version with {depth} layers: {exc}") from exc
        finally:
            pass

    def __m_append(self, genome: Any, before: list[int]) -> list[int]:
        """Add one layer behind the last one; returns its neurons."""
        try:
            first = max(GenomeEditor.NEW_NODE_FIRST, *(key + 1 for key in genome.nodes))
            fresh = list(range(first, first + self.__m_neurons))
            if self.__m_new_key is not None:
                fresh = [self.__m_new_key() for _ in fresh]
            for number, key in enumerate(fresh):
                node = GeneGates.s_Plain(copy.deepcopy(genome.nodes[0]))
                share = number / max(1, self.__m_neurons - 1)
                node.key, node.bias = key, 0.0
                node.time_constant = self.MEMORY_STEPS**share
                genome.nodes[key] = node
            for key in fresh:
                for source in (*self.s_Bands(genome), *before, *fresh):
                    self.__m_link(genome, source, key, self.STRENGTH)
                for target in self.s_Driven(genome):
                    self.__m_link(genome, key, target, self.WHISPER)
            return fresh
        except Exception:
            raise
        finally:
            pass

    def __m_link(self, genome: Any, source: int, target: int, strength: float) -> bool:
        """Add one weak random link; NEAT gives it its real number when it takes over."""
        try:
            links = genome.connections
            link = GeneGates.s_Plain(copy.deepcopy(next(iter(links.values()))))
            link.key, link.enabled = (source, target), True
            link.weight = self.__m_dice.gauss(0.0, strength)
            self.__m_number -= 1
            link.innovation = self.__m_number
            links[(source, target)] = link
            return True
        except Exception:
            raise
        finally:
            pass
