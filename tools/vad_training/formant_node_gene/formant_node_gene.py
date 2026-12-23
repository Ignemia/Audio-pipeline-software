"""neat-python's neuron with the bias of a reset gate."""

import random
from typing import Any

from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.torch_module_host import TorchModuleHost

neat: Any = TorchModuleHost().m_require("neat")


class FormantNodeGene(neat.genes.DefaultNodeGene):
    """The bias only counts for neurons with links to their reset gate; others keep the standard.

    The method names are neat-python's. Without a reset gate it draws exactly the random numbers
    neat-python draws.
    """

    reset_bias: float = GeneGates.OPEN

    def copy(self) -> Any:
        """Return an independent copy."""
        try:
            fresh = super().copy()
            GeneGates.s_TakeBias(fresh, self)
            return fresh
        except Exception:
            raise
        finally:
            pass

    def crossover(self, gene2: Any) -> Any:
        """Normal crossover; the reset bias comes from either parent."""
        try:
            child = super().crossover(gene2)
            if GeneGates.s_Bias(self) != GeneGates.s_Bias(gene2):
                GeneGates.s_TakeBias(child, self if random.random() < 0.5 else gene2)
            else:
                GeneGates.s_TakeBias(child, self)
            return child
        except Exception:
            raise
        finally:
            pass

    def mutate(self, config: Any) -> bool:
        """Normal mutation; a reset bias in use changes like the other bias."""
        try:
            super().mutate(config)
            if GeneGates.s_Bias(self) != GeneGates.OPEN:
                rule = next(a for a in self._gene_attributes if a.name == "bias")
                self.reset_bias = float(rule.mutate_value(self.reset_bias, config))
            return True
        except Exception:
            raise
        finally:
            pass
