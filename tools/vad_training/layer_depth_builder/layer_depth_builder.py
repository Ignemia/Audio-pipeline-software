"""Versions of a network with more or fewer hidden layers that behave nearly the same."""

import copy
import random
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.population_evaluator.utils import (
    Population_Node_Layers,
    Population_Trained_Values,
)


class LayerDepthBuilder:
    """More layers: new ones listen to all bands and to the layer before, but start unheard.

    Fewer layers: neighbours become one, so links between them arrive one step of 20 ms later.
    Every version carries its layer plan, because layers do not follow from its links alone.
    """

    STRENGTH: float = 0.15
    WHISPER: float = 0.01
    MEMORY_STEPS: float = 10.0

    def __init__(self, neurons: int, seed: int) -> None:
        """Bind the size of new layers."""
        try:
            self.__m_neurons: int = max(1, neurons)
            self.__m_dice: random.Random = random.Random(seed)
            self.__m_number: int = 0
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

    def m_versions(self, genome: Any, lowest: int, highest: int) -> dict[int, Any]:
        """Return number of layers -> network; numbers that would be too large are left out."""
        try:
            found = {}
            for depth in range(lowest, highest + 1):
                version = self.m_build(genome, depth)
                values = Population_Trained_Values(version)
                if len(version.nodes) <= N.MAX_NODES and values <= K.MAX_TRAINED_VALUES:
                    found[depth] = version
            if not found:
                raise ValueError("every allowed number of layers makes the network too large")
            return found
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
            for number, key in enumerate(fresh):
                node = copy.deepcopy(genome.nodes[0])
                share = number / max(1, self.__m_neurons - 1)
                node.key, node.bias = key, 0.0
                node.time_constant = self.MEMORY_STEPS**share
                genome.nodes[key] = node
            driven = {target for _, target in genome.connections if target < N.OUTPUT_COUNT}
            unused = 0 if max(driven) > 2 * K.HIGH_FORMANT_FIRST else K.HIGH_BAND_COUNT
            for key in fresh:
                for source in (*range(unused - N.INPUT_COUNT, 0), *before, *fresh):
                    self.__m_link(genome, source, key, self.STRENGTH)
                for target in sorted(driven):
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
            link = copy.deepcopy(next(iter(links.values())))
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
