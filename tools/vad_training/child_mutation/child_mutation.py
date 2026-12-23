"""How the extra copies of a hand-made network differ from it when they enter the training."""

import random
from typing import Any

from tools.vad_training.gene_gates import GeneGates


class ChildMutation:
    """Every kind of change has its own switch; share says how many weights or links it hits.

    A switched-on kind always changes at least one thing, if the network has one to change.
    """

    WEIGHT_LIMIT: float = 8.0
    LEAST_SIZE: float = 0.3  # weights near zero move as if they were this large
    TRIES: int = 30

    def __init__(
        self, step: float = 0.2, share: float = 0.1, change: bool = True, flip: bool = False,
        links_on: bool = False, links_off: bool = False, add_neuron: bool = False,
        remove_neuron: bool = False,
    ) -> None:
        """Store the amounts (0 to 1; step may be larger) and the switches."""
        try:
            self.m_step: float = max(0.0, step)
            self.m_share: float = min(1.0, max(0.0, share))
            self.m_change: bool = change
            self.m_flip: bool = flip
            self.m_links_on: bool = links_on
            self.m_links_off: bool = links_off
            self.m_add_neuron: bool = add_neuron
            self.m_remove_neuron: bool = remove_neuron
        except Exception as exc:
            raise RuntimeError("Failed to initialize ChildMutation") from exc
        finally:
            pass

    def m_apply(self, genome: Any, settings: Any) -> bool:
        """Change one copy; settings are neat-python's genome settings."""
        try:
            if self.m_remove_neuron:  # structure first: new parts keep their first weights
                genome.mutate_delete_node(settings)
            if self.m_links_off:
                for link in self.__m_pick(self.__m_links(genome, True)):
                    link.enabled = False
            if self.m_links_on:
                self.__m_connect(genome, settings)
            if self.m_change:
                for link in self.__m_pick(self.__m_links(genome, True)):
                    link.weight = self.__m_moved(link.weight)
                    GeneGates.s_Change(link, self.__m_moved)
            if self.m_flip:
                for link in self.__m_pick(self.__m_links(genome, True)):
                    link.weight = -link.weight
            if self.m_add_neuron:
                genome.mutate_add_node(settings)
            return True
        except Exception as exc:
            raise ValueError(f"copy cannot be mutated: {exc}") from exc
        finally:
            pass

    def __m_moved(self, value: float) -> float:
        """Return a strength moved by a share of its size."""
        try:
            moved = value + random.gauss(0.0, self.m_step) * max(self.LEAST_SIZE, abs(value))
            return max(-self.WEIGHT_LIMIT, min(self.WEIGHT_LIMIT, moved))
        except Exception:
            raise
        finally:
            pass

    def __m_links(self, genome: Any, enabled: bool) -> list[Any]:
        """Return the links that are switched on (or off), in a fixed order."""
        try:
            return [link for _, link in sorted(genome.connections.items())
                    if link.enabled == enabled]
        except Exception:
            raise
        finally:
            pass

    def __m_pick(self, links: list[Any], total: int = 0) -> list[Any]:
        """Return the share of them, at least one; total is what the share refers to."""
        try:
            count = max(1, round(self.m_share * (total or len(links))))
            return random.sample(links, min(count, len(links)))
        except Exception:
            raise
        finally:
            pass

    def __m_connect(self, genome: Any, settings: Any) -> bool:
        """Switch links on again; without one that is off, a new link is made."""
        try:
            sleeping = self.__m_links(genome, False)
            if sleeping:
                for link in self.__m_pick(sleeping, len(genome.connections)):
                    link.enabled = True
                return True
            before = len(genome.connections)
            for _ in range(self.TRIES):  # neat may draw a pair that is linked already
                genome.mutate_add_connection(settings)
                if len(genome.connections) > before:
                    return True
            return False
        except Exception:
            raise
        finally:
            pass
