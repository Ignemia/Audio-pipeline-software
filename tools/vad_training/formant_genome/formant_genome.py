"""neat-python genome in which formants 4 and 5 start switched off (plan FP1-TRAIN D24)."""

import random
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.first_population import FirstPopulation
from tools.vad_training.formant_connection_gene import FormantConnectionGene
from tools.vad_training.formant_node_gene import FormantNodeGene
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.middle_size_breeder import MiddleSizeBreeder
from tools.vad_training.mutation_drive import MutationDrive
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.torch_module_host import TorchModuleHost

neat: Any = TorchModuleHost().m_require("neat")


class FormantGenome(neat.DefaultGenome):
    """A switched-off formant has no link to its outputs; the high bands stay unused with both off.

    "On" is nothing but the presence of such links, so it is inherited like any other gene. Only
    the switch-on mutation creates the first one. The method names are neat-python's.

    Its genes know two gates (GeneGates). A mutation gives a neuron its first gate weights; with
    the chance for that at 0 every random number is the one it was before gates existed.
    """

    WEIGHT_STDEV: float = 0.5
    SHARED: str = "random_neurons"  # on neat's settings: numbers of the random networks
    GATE_CHANCE: str = "gate_add_prob"  # on neat's settings
    NEW_NEURONS: str = "new_neurons"  # on neat's settings: most neurons of one growth
    GATE_LOSS: float = 0.25  # share of these mutations that take a gate weight away
    GATE_LINKS: int = 3  # most links that reach a gate at once

    @classmethod
    def parse_config(cls, param_dict: dict[str, Any]) -> Any:
        """Read neat's settings for genes with gates."""
        try:
            param_dict["node_gene_type"] = FormantNodeGene
            param_dict["connection_gene_type"] = FormantConnectionGene
            return neat.genome.DefaultGenomeConfig(param_dict, cls.__name__)
        except Exception:
            raise
        finally:
            pass

    def configure_new(self, config: Any) -> bool:
        """Normal start with 8 to 12 neurons, then remove the links of the switched-off parts.

        All random networks use the same neuron numbers. With numbers of their own they would
        differ so much that nearly each became a species, too many for the population.

        A training of a specialist was told what they look like, see FirstPopulation.
        """
        usual = config.num_hidden, config.node_indexer
        try:
            told = getattr(config, FirstPopulation.PLACE, None)
            if told is not None:
                done = self.__m_wired(config, told)
                usual = config.num_hidden, config.node_indexer  # it goes on after the shared ones
                return done
            if not hasattr(config, self.SHARED):
                keys = [config.get_new_node_key({}) for _ in range(K.NEAT_HIDDEN_MOST)]
                setattr(config, self.SHARED, keys)
                usual = config.num_hidden, config.node_indexer
            config.num_hidden = random.randint(K.NEAT_HIDDEN_LEAST, K.NEAT_HIDDEN_MOST)
            config.node_indexer = iter(getattr(config, self.SHARED))
            super().configure_new(config)
            for key in [key for key in self.connections if self.__m_locked(key, set())]:
                del self.connections[key]
            return True
        except Exception:
            raise
        finally:
            config.num_hidden, config.node_indexer = usual

    def __m_wired(self, config: Any, told: FirstPopulation) -> bool:
        """Become a random network of a wanted design or size."""
        try:
            if not hasattr(config, self.SHARED):
                setattr(config, self.SHARED,
                        [config.get_new_node_key({}) for _ in range(told.m_most())])
            if not hasattr(config, FirstPopulation.MADE):
                setattr(config, FirstPopulation.MADE, [])
            neurons, links = told.m_wire(list(config.input_keys), getattr(config, self.SHARED),
                                         getattr(config, FirstPopulation.MADE))
            for key in (*config.output_keys, *neurons):
                self.nodes[key] = self.create_node(config, key)
            for ends in links:
                number = config.innovation_tracker.get_innovation_number(
                    *ends, "initial_connection")
                self.connections[ends] = self.create_connection(config, *ends, number)
            return True
        except Exception as exc:
            raise ValueError(f"no first network: {exc}") from exc
        finally:
            pass

    def __getstate__(self) -> dict[str, Any]:
        """Leave out what only counts within one generation, in files and in copies."""
        try:
            return {name: value for name, value in self.__dict__.items()
                    if name != MutationDrive.STORED}
        except Exception:
            raise
        finally:
            pass

    def __setstate__(self, state: dict[str, Any]) -> bool:
        """Read a network; genes from before the gates become ones that can have them."""
        try:
            self.__dict__.update(state)
            for genes, kind in (
                (self.connections, FormantConnectionGene), (self.nodes, FormantNodeGene),
            ):
                for gene in genes.values():
                    if type(gene) is not kind:
                        gene.__class__ = kind
            return True
        except Exception:
            raise
        finally:
            pass

    def configure_crossover(self, genome1: Any, genome2: Any, config: Any) -> bool:
        """Normal crossover with the frame of the fitter parent, then half way in size."""
        try:
            super().configure_crossover(genome1, genome2, config)
            first = genome1.fitness > genome2.fitness
            fitter, other = (genome1, genome2) if first else (genome2, genome1)
            self.layer_plan: dict[int, int] = dict(getattr(fitter, "layer_plan", None) or {})
            MutationDrive.s_Mix(self, genome1, genome2)
            tracker = config.innovation_tracker
            pairs = MiddleSizeBreeder(
                random.Random(random.getrandbits(32)), tracker and tracker.get_innovation_number
            )
            pairs.m_fit(self, other, pairs.m_goal(fitter, other))
            return True
        except Exception:
            raise
        finally:
            pass

    def mutate_add_connection(self, config: Any) -> bool:
        """Normal new link, taken back when it would touch a switched-off part."""
        try:
            active = set(self.m_get_active_formants())
            before = set(self.connections)
            super().mutate_add_connection(config)
            for key in set(self.connections) - before:
                if self.__m_locked(key, active):
                    del self.connections[key]
            return True
        except Exception:
            raise
        finally:
            pass

    def mutate_add_node(self, config: Any) -> bool:
        """Grow by one to the set number of neurons at once, while there is room."""
        try:
            for _ in range(random.randint(1, max(1, getattr(config, self.NEW_NEURONS, 1)))):
                self.__m_add_node(config)
                if len(self.nodes) >= K.MAX_NEURONS:
                    break
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_add_node(self, config: Any) -> bool:
        """Normal new neuron in a link; what the link told the gates now comes from the neuron."""
        try:
            gated = [key for key, link in self.connections.items()
                     if link.enabled and any(GeneGates.s_Of(link))]
            known = set(self.nodes)
            super().mutate_add_node(config)
            for key in [key for key in gated if not self.connections[key].enabled]:
                for fresh in set(self.nodes) - known:
                    GeneGates.s_Take(self.connections[(fresh, key[1])], self.connections[key])
            return True
        except Exception:
            raise
        finally:
            pass

    def m_change_gates(self, chance: float) -> bool:
        """With this chance, let a few links reach a gate of one neuron, or take one away."""
        try:
            if chance <= 0.0 or random.random() >= chance:
                return False
            links = [link for _, link in sorted(self.connections.items()) if link.enabled]
            if not links:  # child mutation can switch every link off
                return False
            gated = [link for link in links if any(GeneGates.s_Of(link))]
            if gated and random.random() < self.GATE_LOSS:
                link = random.choice(gated)
                lost = random.choice([k for k in GeneGates.KINDS if getattr(link, k)])
                setattr(link, lost, 0.0)
                return True
            target = random.choice(sorted({link.key[1] for link in links}))
            kind = random.choice(GeneGates.KINDS)
            free = [k for k in links if k.key[1] == target and not getattr(k, kind)]
            for link in random.sample(free, min(len(free), random.randint(1, self.GATE_LINKS))):
                setattr(link, kind, random.gauss(0.0, self.WEIGHT_STDEV))
            node = self.nodes[target]
            if kind == GeneGates.RESET and GeneGates.s_Bias(node) == GeneGates.OPEN:
                node.reset_bias = GeneGates.OPEN + random.gauss(0.0, self.WEIGHT_STDEV)
            return bool(free)
        except Exception:
            raise
        finally:
            pass

    def mutate_delete_node(self, config: Any) -> int:
        """Normal loss of a neuron, but the last one stays, and one with all the links: an empty
        network cannot breed. Returns the number of the neuron, -1 for none, as neat does.
        """
        try:
            if sum(key not in config.output_keys for key in self.nodes) < 2:
                return -1
            nodes, links = dict(self.nodes), dict(self.connections)
            gone = int(super().mutate_delete_node(config))
            if not self.connections or gone in getattr(self, "answers", ()):
                self.nodes, self.connections = nodes, links
                return -1
            return gone
        except Exception:
            raise
        finally:
            pass

    def mutate_delete_connection(self) -> bool:
        """Normal loss of a link, but the last one stays."""
        try:
            if len(self.connections) < 2:
                return False
            super().mutate_delete_connection()
            return True
        except Exception:
            raise
        finally:
            pass

    def mutate(self, config: Any) -> bool:
        """Normal mutation, then with a small probability switch one formant on.

        Children of networks that did badly are changed more strongly (MutationDrive).
        """
        usual = MutationDrive.s_Strengthen(config, MutationDrive.s_Of(self))
        try:
            if config.connection_gene_type is not FormantConnectionGene:  # an old run goes on
                config.connection_gene_type = FormantConnectionGene
                config.node_gene_type = FormantNodeGene
            super().mutate(config)
            self.m_change_gates(getattr(config, self.GATE_CHANCE, 0.0))
            off = [] if NetworkShape.s_IsSingle() else self.__m_off_formants()
            if off and random.random() < K.HIGH_FORMANT_ON_PROBABILITY:
                self.__m_switch_on(config, random.choice(off))
            MutationDrive.s_Forget(self)
            return True
        except Exception:
            raise
        finally:
            for name, value in usual.items():
                setattr(config, name, value)

    def m_get_active_formants(self) -> tuple[int, ...]:
        """Return which of the five formants (0 to 4) this genome drives."""
        try:
            targets = {target for _, target in self.connections}
            return tuple(
                formant
                for formant in range(N.FORMANT_COUNT)
                if formant < K.HIGH_FORMANT_FIRST or targets & set(self.s_OutputKeys(formant))
            )
        except Exception as exc:
            return AppLog.s_Handled(exc, tuple(range(K.HIGH_FORMANT_FIRST)))
        finally:
            pass

    @staticmethod
    def s_OutputKeys(formant: int) -> tuple[int, int]:
        """Return the output node keys of a formant: base and range."""
        try:
            return (N.BAND_FIRST + 2 * formant, N.BAND_FIRST + 2 * formant + 1)
        except Exception as exc:
            return AppLog.s_Handled(exc, (0, 0))
        finally:
            pass

    @staticmethod
    def s_HighBandKeys() -> tuple[int, ...]:
        """Return the neat input keys (-1 is the first band) of the high bands."""
        try:
            return tuple(
                -(band + 1) for band in range(N.INPUT_COUNT - K.HIGH_BAND_COUNT, N.INPUT_COUNT)
            )
        except Exception as exc:
            return AppLog.s_Handled(exc, ())
        finally:
            pass

    def __m_off_formants(self) -> list[int]:
        """Return the formants that are switched off."""
        try:
            active = set(self.m_get_active_formants())
            return [formant for formant in range(N.FORMANT_COUNT) if formant not in active]
        except Exception:
            raise
        finally:
            pass

    def __m_locked(self, key: tuple[int, int], active: set[int]) -> bool:
        """True for a link into a switched-off output, or from a high band with both off."""
        try:
            source, target = key
            if NetworkShape.s_IsSingle():
                return N.OPEN < target < N.OUTPUT_COUNT
            high = range(K.HIGH_FORMANT_FIRST, N.FORMANT_COUNT)
            off_outputs = {
                node for formant in high if formant not in active
                for node in self.s_OutputKeys(formant)
            }
            unused_bands = not active & set(high) and source in self.s_HighBandKeys()
            return target in off_outputs or unused_bands
        except Exception:
            raise
        finally:
            pass

    def __m_switch_on(self, config: Any, formant: int) -> bool:
        """Link the high bands to the formant's two outputs with small random weights."""
        try:
            for target in self.s_OutputKeys(formant):
                for source in self.s_HighBandKeys():
                    weight = random.gauss(0.0, self.WEIGHT_STDEV)
                    self.add_connection(config, source, target, weight, True)
            return True
        except Exception:
            raise
        finally:
            pass
