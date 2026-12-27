"""neat-python genome with the three answer neurons in front of the output."""

from typing import Any

from tools.vad_training.answer_wiring import AnswerWiring
from tools.vad_training.formant_genome import FormantGenome


class AnswerGenome(FormantGenome):
    """After every change it is put in order: only the answer neurons speak to the gate, each with
    its sign, and to nothing else. What another neuron or an input wanted to tell the gate goes to
    the answer neuron with the same effect. The method names are neat-python's.
    """

    def configure_new(self, config: Any) -> bool:
        """A random network as usual, put in order."""
        try:
            return super().configure_new(config) and AnswerWiring.s_Order(self, config)
        except Exception:
            raise
        finally:
            pass

    def configure_crossover(self, genome1: Any, genome2: Any, config: Any) -> bool:
        """A child of two as usual, put in order."""
        try:
            made = super().configure_crossover(genome1, genome2, config)
            return made and AnswerWiring.s_Order(self, config)
        except Exception:
            raise
        finally:
            pass

    def mutate(self, config: Any) -> bool:
        """Changed as usual, then put in order."""
        try:
            return super().mutate(config) and AnswerWiring.s_Order(self, config)
        except Exception:
            raise
        finally:
            pass
