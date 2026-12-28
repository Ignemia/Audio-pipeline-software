"""Changes a copy of a network, with undo and checks. Knows nothing about the window."""

import copy
import pickle
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator.utils import (
    Population_Node_Layers,
    Population_Trained_Values,
)
from tools.vad_training.torch_module_host import TorchModuleHost


class GenomeEditor:
    """Neurons are numbers from 0 (outputs first); inputs are -1, -2, ... as in neat-python."""

    NEW_NODE_FIRST: int = 1_000_000
    WEIGHT_LIMIT: float = 8.0
    BIAS_LIMIT: float = 6.0
    MEMORY_LIMIT: float = 60.0

    def __init__(self, genome: Any) -> None:
        """Start from a copy; the original stays as it is."""
        try:
            self.__m_genome: Any = copy.deepcopy(genome)
            self.__m_past: list[Any] = []
            self.__m_future: list[Any] = []
            links = self.__m_genome.connections.values()
            # translated and extended networks already hold neurons numbered like new ones
            self.__m_next_node: int = max(
                self.NEW_NODE_FIRST, *(key + 1 for key in self.__m_genome.nodes)
            )
            self.__m_next_link: int = min([0, *(link.innovation for link in links)]) - 1
        except Exception as exc:
            raise RuntimeError("Failed to initialize GenomeEditor") from exc
        finally:
            pass

    @staticmethod
    def s_RemoveLoose(genome: Any) -> int:
        """Remove neurons that no input reaches and that reach no output; returns how many.

        Only links that are switched on count, over any number of other neurons.
        """
        try:
            onward: dict[int, list[int]] = {}
            backward: dict[int, list[int]] = {}
            for (source, target), link in genome.connections.items():
                if link.enabled:
                    onward.setdefault(source, []).append(target)
                    backward.setdefault(target, []).append(source)
            joined: set[int] = set()
            for starts, ways in (
                ([key for key in onward if key < 0], onward), (range(N.OUTPUT_COUNT), backward)
            ):
                seen, ahead = set(starts), list(starts)
                while ahead:
                    fresh = set(ways.get(ahead.pop(), ())) - seen
                    seen |= fresh
                    ahead += fresh
                joined |= seen
            loose = {key for key in genome.nodes if key >= N.OUTPUT_COUNT and key not in joined}
            for key in loose:
                del genome.nodes[key]
            for ends in [ends for ends in genome.connections if loose & set(ends)]:
                del genome.connections[ends]
            plan = getattr(genome, "layer_plan", None) or {}
            genome.layer_plan = {key: place for key, place in plan.items() if key not in loose}
            return len(loose)
        except Exception as exc:
            raise ValueError(f"loose neurons cannot be removed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Blank(pattern: Any) -> Any:
        """Return an empty network: the inputs and outputs of another one, nothing between."""
        try:
            genome = copy.deepcopy(pattern)
            genome.nodes = {key: genome.nodes[key] for key in range(N.OUTPUT_COUNT)}
            for node in genome.nodes.values():
                node.bias, node.time_constant = 0.0, 1.0
                GeneGates.s_Plain(node)
            genome.connections, genome.layer_plan, genome.fitness = {}, {}, None
            return genome
        except Exception as exc:
            raise ValueError(f"no empty network: {exc}") from exc
        finally:
            pass

    def m_get_genome(self) -> Any:
        """Return the edited network (live object)."""
        try:
            return self.__m_genome
        except Exception as exc:
            return AppLog.s_Handled(exc, None)
        finally:
            pass

    def m_is_changed(self) -> bool:
        """Return True when there is something to undo."""
        try:
            return bool(self.__m_past)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_get_layers(self) -> dict[int, int]:
        """Return the layer of every neuron; they follow from the links."""
        try:
            return Population_Node_Layers(self.__m_genome, N.OUTPUT_COUNT)
        except Exception as exc:
            return AppLog.s_Handled(exc, {})
        finally:
            pass

    def m_add_node(self, layer: int = 0) -> ServiceResult[int]:
        """Add a neuron without effect; in a later layer it hangs on a neuron of the one before."""
        try:
            before = [
                key
                for key, depth in self.m_get_layers().items()
                if key >= N.OUTPUT_COUNT and depth == layer - 1
            ]
            if layer > 0 and not before:
                return self.s_Refuse(f"Layer {layer} is empty, so nothing can follow it")
            self.__m_remember()
            key = self.__m_new_node(0.0, 1.0)
            if layer > 0:
                self.__m_new_link(before[0], key, 0.0)
            return self.__m_accept(key)
        except Exception as exc:
            return AppLog.s_Handled(exc, self.s_Refuse(str(exc)))
        finally:
            pass

    def m_split_link(self, source: int, target: int) -> ServiceResult[int]:
        """Put a new neuron in the middle of a link; the behaviour stays nearly the same."""
        try:
            if (source, target) not in self.__m_genome.connections:
                return self.s_Refuse("That link does not exist")
            self.__m_remember()
            return self.__m_accept(self.__m_split(source, target))
        except Exception as exc:
            return AppLog.s_Handled(exc, self.s_Refuse(str(exc)))
        finally:
            pass

    def m_add_layer(self, after_layer: int, nodes: int = 1) -> ServiceResult[list[int]]:
        """Add a layer: the strongest links leaving after_layer (-1: the inputs) pass through it."""
        try:
            layers = self.m_get_layers()
            leaving = [
                (abs(link.weight), key)
                for key, link in self.__m_genome.connections.items()
                if link.enabled
                and (layers.get(key[0], -1) if key[0] >= 0 else -1) == after_layer
                and layers.get(key[1], 0) > after_layer
            ]
            if not leaving:
                return self.s_Refuse("No link leaves that layer")
            plan = getattr(self.__m_genome, "layer_plan", None)
            if plan and layers[0] >= N.MAX_LAYERS - 1:
                return self.s_Refuse(f"At most {N.MAX_LAYERS - 1} hidden layers are possible")
            self.__m_remember()
            chosen = sorted(leaving, reverse=True)[: max(1, nodes)]
            fresh = [self.__m_split(*key) for _, key in chosen]
            if plan:  # these layers do not follow from the links: make room for the new one
                moved = {key: depth + (depth > after_layer) for key, depth in layers.items()
                         if key >= N.OUTPUT_COUNT}
                self.__m_genome.layer_plan = {**moved, **dict.fromkeys(fresh, after_layer + 1)}
            return self.__m_accept(fresh)
        except Exception as exc:
            return AppLog.s_Handled(exc, self.s_Refuse(str(exc)))
        finally:
            pass

    def m_add_link(self, source: int, target: int, weight: float = 1.0) -> ServiceResult[bool]:
        """Connect two neurons, or an input and a neuron; backwards means memory."""
        try:
            genome = self.__m_genome
            if target not in genome.nodes:
                return self.s_Refuse("A link must end at a neuron")
            if source >= 0 and source not in genome.nodes:
                return self.s_Refuse("That neuron does not exist")
            if source < 0 and -source > NetworkShape.s_Inputs():
                return self.s_Refuse("That input does not exist")
            if 0 <= source < N.OUTPUT_COUNT and source != target:
                return self.s_Refuse("Outputs can only feed back into themselves")
            old = genome.connections.get((source, target))
            if old is not None and old.enabled:
                return self.s_Refuse("These two are already connected")
            self.__m_remember()
            if old is not None:
                old.enabled, old.weight = True, self.s_Clamp(weight, self.WEIGHT_LIMIT)
            else:
                self.__m_new_link(source, target, weight)
            return self.__m_accept(True)
        except Exception as exc:
            return AppLog.s_Handled(exc, self.s_Refuse(str(exc)))
        finally:
            pass

    def m_set_weight(
        self, source: int, target: int, weight: float, strength: str = GeneGates.VALUE
    ) -> ServiceResult[bool]:
        """Change one of a link's strengths (see GeneGates) within the limits evolution has."""
        try:
            link = self.__m_genome.connections.get((source, target))
            if link is None:
                return self.s_Refuse("That link does not exist")
            self.__m_remember()
            setattr(self.__m_genome.connections[(source, target)], strength,
                    self.s_Clamp(weight, self.WEIGHT_LIMIT))
            return self.__m_accept(True)
        except Exception as exc:
            return AppLog.s_Handled(exc, self.s_Refuse(str(exc)))
        finally:
            pass

    def m_set_node(
        self, node: int, bias: float, time_constant: float, reset_bias: float | None = None
    ) -> ServiceResult[bool]:
        """Change a neuron's bias and memory (in 20 ms steps), and how open its reset gate is."""
        try:
            if node not in self.__m_genome.nodes:
                return self.s_Refuse("That neuron does not exist")
            self.__m_remember()
            gene = self.__m_genome.nodes[node]
            gene.bias = self.s_Clamp(bias, self.BIAS_LIMIT)
            gene.time_constant = min(self.MEMORY_LIMIT, max(1.0, float(time_constant)))
            if reset_bias is not None:
                gene.reset_bias = self.s_Clamp(reset_bias, self.BIAS_LIMIT)
            return self.__m_accept(True)
        except Exception as exc:
            return AppLog.s_Handled(exc, self.s_Refuse(str(exc)))
        finally:
            pass

    def m_remove(self, item: tuple[int, ...]) -> ServiceResult[bool]:
        """Remove a link (source, target), or a neuron (key,) with all its links."""
        try:
            genome = self.__m_genome
            if len(item) == 2:
                if item not in genome.connections:
                    return self.s_Refuse("That link does not exist")
                self.__m_remember()
                del genome.connections[item]
                return self.__m_accept(True)
            key = item[0]
            if key < N.OUTPUT_COUNT:
                return self.s_Refuse("Inputs and outputs cannot be removed")
            if key not in genome.nodes:
                return self.s_Refuse("That neuron does not exist")
            self.__m_remember()
            del genome.nodes[key]
            for link in [link for link in genome.connections if key in link]:
                del genome.connections[link]
            return self.__m_accept(True)
        except Exception as exc:
            return AppLog.s_Handled(exc, self.s_Refuse(str(exc)))
        finally:
            pass

    def m_undo(self) -> bool:
        """One step back; False when there is none."""
        try:
            if not self.__m_past:
                return False
            self.__m_future.append(self.__m_genome)
            self.__m_genome = self.__m_past.pop()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_redo(self) -> bool:
        """One step forward again; False when there is none."""
        try:
            if not self.__m_future:
                return False
            self.__m_past.append(self.__m_genome)
            self.__m_genome = self.__m_future.pop()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_check(self) -> ServiceResult[bool]:
        """Return an error with the reason when the network cannot take part."""
        try:
            genome = self.__m_genome
            values = Population_Trained_Values(genome)
            if len(genome.nodes) > K.MAX_NEURONS:
                return self.s_Refuse(f"Too many neurons: at most {K.MAX_NEURONS}")
            if values > K.MAX_TRAINED_VALUES:
                return self.s_Refuse(f"Too many values: at most {K.MAX_TRAINED_VALUES}")
            heard = {ends[1] for ends, link in genome.connections.items() if link.enabled}
            if N.OPEN not in heard:
                return self.s_Refuse("Nothing is connected to the output that opens")
            return ServiceResult.s_Ok(True, f"{len(genome.nodes)} neurons, {values} values")
        except Exception as exc:
            return AppLog.s_Handled(exc, self.s_Refuse(str(exc)))
        finally:
            pass

    def __m_remember(self) -> bool:
        """Keep the state before a change; a new change ends the redo line."""
        try:
            # pickling is ten times faster than deepcopy; large networks take 1,500 edits
            self.__m_past.append(pickle.loads(pickle.dumps(self.__m_genome)))
            self.__m_future.clear()
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_accept(self, value: Any) -> ServiceResult[Any]:
        """Keep the change if the result is within the limits, else take it back."""
        try:
            genome = self.__m_genome
            too_big = len(genome.nodes) > K.MAX_NEURONS
            if too_big or Population_Trained_Values(genome) > K.MAX_TRAINED_VALUES:
                self.__m_genome = self.__m_past.pop()
                return self.s_Refuse(
                    f"At most {K.MAX_NEURONS} neurons and {K.MAX_TRAINED_VALUES} values are allowed"
                )
            return ServiceResult.s_Ok(value, "changed")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Refuse(reason: str) -> ServiceResult[Any]:
        """Return the reason a change is not possible."""
        try:
            return ServiceResult.s_Err(reason, StatusCode.INVALID_PARAMETER)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Clamp(value: float, limit: float) -> float:
        """Return the value within plus or minus limit."""
        try:
            return max(-limit, min(limit, float(value)))
        except Exception:
            raise
        finally:
            pass

    def __m_new_node(self, bias: float, time_constant: float) -> int:
        """Create a neuron from an existing one, so it has every property evolution expects."""
        try:
            gene = GeneGates.s_Plain(copy.deepcopy(self.__m_genome.nodes[0]))
            key = self.__m_next_node
            self.__m_next_node += 1
            gene.key, gene.bias, gene.time_constant = key, bias, time_constant
            self.__m_genome.nodes[key] = gene
            return key
        except Exception:
            raise
        finally:
            pass

    def __m_new_link(self, source: int, target: int, weight: float) -> bool:
        """Create a link; GuidedReproduction gives it its real number later."""
        try:
            links = self.__m_genome.connections
            pattern = next(iter(links.values()), None)
            if pattern is None:  # the first link of a network that was started empty
                genes = TorchModuleHost().m_require("tools.vad_training.formant_connection_gene")
                pattern = genes.FormantConnectionGene((source, target), innovation=0)
            link = GeneGates.s_Plain(copy.deepcopy(pattern))
            link.key, link.enabled = (source, target), True
            link.weight, link.innovation = self.s_Clamp(weight, self.WEIGHT_LIMIT), (
                self.__m_next_link
            )
            self.__m_next_link -= 1
            links[(source, target)] = link
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_split(self, source: int, target: int) -> int:
        """Replace a link by source -> new neuron -> target."""
        try:
            old = self.__m_genome.connections[(source, target)]
            key = self.__m_new_node(0.0, 1.0)
            self.__m_new_link(source, key, 1.0)
            self.__m_new_link(key, target, old.weight)
            GeneGates.s_Take(self.__m_genome.connections[(key, target)], old)
            del self.__m_genome.connections[(source, target)]
            return key
        except Exception:
            raise
        finally:
            pass
