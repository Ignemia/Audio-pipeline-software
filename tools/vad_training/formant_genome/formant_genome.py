"""neat-python genome in which formants 4 and 5 start switched off (plan FP1-TRAIN D24)."""

import random
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.mutation_drive import MutationDrive
from tools.vad_training.torch_module_host import TorchModuleHost

neat: Any = TorchModuleHost().m_require("neat")


class FormantGenome(neat.DefaultGenome):
    """A switched-off formant has no link to its outputs; the high bands stay unused with both off.

    "On" is nothing but the presence of such links, so it is inherited like any other gene. Only
    the switch-on mutation creates the first one. The method names are neat-python's.
    """

    WEIGHT_STDEV: float = 0.5
    SHARED: str = "random_neurons"  # on neat's settings: numbers of the random networks

    def configure_new(self, config: Any) -> bool:
        """Normal start with 8 to 12 neurons, then remove the links of the switched-off parts.

        All random networks use the same neuron numbers. With numbers of their own they would
        differ so much that nearly each became a species, too many for the population.
        """
        usual = config.num_hidden, config.node_indexer
        try:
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

    def __getstate__(self) -> dict[str, Any]:
        """Leave out what only counts within one generation, in files and in copies."""
        try:
            return {name: value for name, value in self.__dict__.items()
                    if name != MutationDrive.STORED}
        except Exception:
            raise
        finally:
            pass

    def configure_crossover(self, genome1: Any, genome2: Any, config: Any) -> bool:
        """Normal crossover; the layers come from the fitter parent, like its extra neurons."""
        try:
            super().configure_crossover(genome1, genome2, config)
            fitter = genome1 if genome1.fitness > genome2.fitness else genome2
            self.layer_plan: dict[int, int] = dict(getattr(fitter, "layer_plan", None) or {})
            MutationDrive.s_Mix(self, genome1, genome2)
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

    def mutate(self, config: Any) -> bool:
        """Normal mutation, then with a small probability switch one formant on.

        Children of networks that did badly are changed more strongly (MutationDrive).
        """
        usual = MutationDrive.s_Strengthen(config, MutationDrive.s_Of(self))
        try:
            super().mutate(config)
            off = self.__m_off_formants()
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
        except Exception:
            return tuple(range(K.HIGH_FORMANT_FIRST))
        finally:
            pass

    @staticmethod
    def s_OutputKeys(formant: int) -> tuple[int, int]:
        """Return the output node keys of a formant: base and range (key 0 is Activate)."""
        try:
            return (1 + 2 * formant, 2 + 2 * formant)
        except Exception:
            return (0, 0)
        finally:
            pass

    @staticmethod
    def s_HighBandKeys() -> tuple[int, ...]:
        """Return the neat input keys (-1 is the first band) of the high bands."""
        try:
            return tuple(
                -(band + 1) for band in range(N.INPUT_COUNT - K.HIGH_BAND_COUNT, N.INPUT_COUNT)
            )
        except Exception:
            return ()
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
