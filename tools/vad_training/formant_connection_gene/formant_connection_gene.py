"""neat-python's link with two more strengths: to the hold and the reset gate of its neuron."""

import random
from typing import Any

from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.torch_module_host import TorchModuleHost

neat: Any = TorchModuleHost().m_require("neat")


class FormantConnectionGene(neat.genes.DefaultConnectionGene):
    """0 means no link to that gate. The method names are neat-python's.

    Without gate weights it draws exactly the random numbers neat-python draws.
    """

    hold_weight: float = 0.0
    reset_weight: float = 0.0

    def copy(self) -> Any:
        """Return an independent copy."""
        try:
            fresh = super().copy()
            GeneGates.s_Take(fresh, self)
            return fresh
        except Exception:
            raise
        finally:
            pass

    def crossover(self, gene2: Any) -> Any:
        """Normal crossover; both gate weights come from the same parent."""
        try:
            child = super().crossover(gene2)
            if any(GeneGates.s_Of(self)) or any(GeneGates.s_Of(gene2)):
                GeneGates.s_Take(child, self if random.random() < 0.5 else gene2)
            return child
        except Exception:
            raise
        finally:
            pass

    def mutate(self, config: Any) -> bool:
        """Normal mutation; gate weights change like the other weight."""
        try:
            super().mutate(config)
            rule = next(a for a in self._gene_attributes if a.name == GeneGates.VALUE)
            strengths = GeneGates.s_Of(self)
            if any(strengths):
                moved = [rule.mutate_value(value, config) if value else 0.0 for value in strengths]
                GeneGates.s_Set(self, *moved)
            return True
        except Exception:
            raise
        finally:
            pass

    def distance(self, other: Any, config: Any) -> float:
        """Normal distance plus the difference of the gate weights."""
        try:
            apart = sum(
                abs(own - known)
                for own, known in zip(GeneGates.s_Of(self), GeneGates.s_Of(other), strict=True)
            )
            usual = float(super().distance(other, config))
            return usual + apart * float(config.compatibility_weight_coefficient)
        except Exception:
            raise
        finally:
            pass
