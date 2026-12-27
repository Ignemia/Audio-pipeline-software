"""neat-python genome with the three answer neurons in front of the output."""

import random
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.formant_genome import FormantGenome


class AnswerGenome(FormantGenome):
    """After every change it is put in order: only the answer neurons speak to the gate, each with
    its sign, and to nothing else. What another neuron or an input wanted to tell the gate goes to
    the answer neuron with the same effect. The method names are neat-python's.

    The numbers of the answer neurons are the same in all networks of a population.
    """

    KEYS: str = "answer_neurons"  # on neat's settings
    LEAST: float = 0.1  # weight of an answer neuron's link to the gate
    HEARS: int = 2  # links that an answer neuron gets when it hears nothing

    def configure_new(self, config: Any) -> bool:
        """A random network as usual, put in order."""
        try:
            if not hasattr(config, self.KEYS):
                setattr(config, self.KEYS, tuple(
                    config.get_new_node_key({}) for _ in AnswerNeurons.ROLES))
            return super().configure_new(config) and self.__m_order(config)
        except Exception:
            raise
        finally:
            pass

    def configure_crossover(self, genome1: Any, genome2: Any, config: Any) -> bool:
        """A child of two as usual, put in order."""
        try:
            return super().configure_crossover(genome1, genome2, config) and self.__m_order(config)
        except Exception:
            raise
        finally:
            pass

    def mutate(self, config: Any) -> bool:
        """Changed as usual, then put in order."""
        try:
            return super().mutate(config) and self.__m_order(config)
        except Exception:
            raise
        finally:
            pass

    def __m_link(self, config: Any, ends: tuple[int, int], weight: float) -> bool:
        """Add a link, or set the weight of the one there is."""
        try:
            if ends not in self.connections:
                self.connections[ends] = self.create_connection(
                    config, *ends, config.innovation_tracker.get_innovation_number(
                        *ends, "add_connection"))
            link = self.connections[ends]
            link.weight, link.enabled = weight, True
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_order(self, config: Any) -> bool:
        """Make the network keep the rules."""
        try:
            keys = getattr(config, self.KEYS)
            self.answers: tuple[int, ...] = keys  # what costs nothing, see NeuronPrice
            for key in keys:
                if key not in self.nodes:
                    self.nodes[key] = self.create_node(config, key)
            own, *refusing = keys
            for ends, link in list(self.connections.items()):
                source, target = ends
                if source in keys and target != N.OPEN or N.OPEN < target < N.OUTPUT_COUNT:
                    del self.connections[ends]
                elif target == N.OPEN and source not in keys:
                    del self.connections[ends]
                    to = own if link.weight > 0.0 else random.choice(refusing)
                    if link.enabled and link.weight and source != N.OPEN and (
                        source, to) not in self.connections:
                        self.__m_link(config, (source, to), abs(link.weight))
            for key, role in zip(keys, AnswerNeurons.ROLES, strict=True):
                known = self.connections.get((key, N.OPEN))
                strength = abs(known.weight) if known is not None else 1.0
                self.__m_link(config, (key, N.OPEN),
                              AnswerNeurons.SIGNS[role] * max(self.LEAST, strength))
                if not any(target == key and link.enabled
                           for (_, target), link in self.connections.items()):
                    free = [one for one in (*config.input_keys, *self.nodes)
                            if one not in keys and not 0 <= one < N.OUTPUT_COUNT]
                    for source in random.sample(free, min(self.HEARS, len(free))):
                        self.__m_link(config, (source, key), random.gauss(0.0, 1.0))
            return True
        except Exception as exc:
            raise ValueError(f"the answer neurons cannot be put in order: {exc}") from exc
        finally:
            pass
