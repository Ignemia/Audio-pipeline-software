"""Reads a network as a graph of signs, and finds traits in it."""

from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.trait import Trait

Graph = dict[int, tuple[dict[int, int], dict[int, int]]]


class TraitReader:
    """The graph has for every neuron that reaches the gate what it hears and what it speaks to,
    each with the sign of the link as Trait tells it. Links that hardly matter are left out: a
    neuron's own strongest link is the measure.
    """

    FAINT: float = 0.2  # of the strongest input of a neuron; weaker ones do not count
    MOST: int = 12  # inputs of a neuron that count, the strongest
    STEPS: int = 4  # neurons between one and the output that are followed

    @staticmethod
    def s_Influence(genome: Any) -> dict[int, float]:
        """Return how a neuron moves the gate: all its ways there, added up."""
        try:
            ahead: dict[int, list[tuple[int, float]]] = {
                key: [] for key in genome.nodes if key >= N.OUTPUT_COUNT}
            for (source, target), link in genome.connections.items():
                if link.enabled and source in ahead and source != target:
                    ahead[source].append((target, link.weight))
            moved = dict.fromkeys(ahead, 0.0)
            for _ in range(TraitReader.STEPS):
                moved = {key: sum(weight * (1.0 if target == N.OPEN else moved.get(target, 0.0))
                                  for target, weight in links) for key, links in ahead.items()}
            return moved
        except Exception as exc:
            raise ValueError(f"the ways to the output cannot be followed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Graph(genome: Any) -> Graph:
        """Return for every neuron (heard, spoken to), both by the other end; inputs are negative
        and the gate is Trait.GATE.
        """
        try:
            turned = {key: 1 if way > 0.0 else -1
                      for key, way in TraitReader.s_Influence(genome).items() if way}
            graph: Graph = {key: ({}, {}) for key in turned}
            heard: dict[int, list[tuple[float, int, int]]] = {key: [] for key in turned}
            for (source, target), link in genome.connections.items():
                if not link.enabled or not link.weight or source == target:
                    continue
                sign = 1 if link.weight > 0.0 else -1
                if target == N.OPEN and source in turned:
                    graph[source][1][Trait.GATE] = sign * turned[source]
                elif target in turned and (source < 0 or source in turned):
                    heard[target].append((
                        abs(link.weight), source, sign * turned[target] * turned.get(source, 1)))
            for key, links in heard.items():
                links.sort(reverse=True)
                for strength, source, sign in links[: TraitReader.MOST]:
                    if strength < TraitReader.FAINT * links[0][0]:
                        break
                    graph[key][0][source] = sign
                    if source > 0:
                        graph[source][1][key] = sign
            return graph
        except Exception as exc:
            raise ValueError(f"the network cannot be read: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Match(graph: Graph, trait: Trait) -> tuple[int, ...] | None:
        """Return the neurons that play the neurons 1, 2, ... of a trait; None: it is not there.

        Whatever else these neurons are linked to does not matter.
        """
        try:
            count = trait.m_neurons()
            wanted: list[list[tuple[int, int, int]]] = [[] for _ in range(count + 1)]
            for source, target, sign in trait.m_links:  # looked at once both ends are chosen
                wanted[max(source, target)].append((source, target, sign))

            def Extend(chosen: tuple[int, ...]) -> tuple[int, ...] | None:
                """Choose the next neuron."""
                place = len(chosen) + 1
                if place > count:
                    return chosen
                for key in graph:
                    if key in chosen:
                        continue
                    own = (*chosen, key)
                    if all((graph[own[target - 1]][0].get(source) if source < 0 else
                            graph[own[source - 1]][1].get(own[target - 1] if target else target))
                           == sign for source, target, sign in wanted[place]):
                        found = Extend(own)
                        if found is not None:
                            return found
                return None

            return Extend(())
        except Exception as exc:
            raise ValueError(f"the trait cannot be looked for: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Of(genome: Any, traits: list[Trait]) -> list[tuple[Trait, tuple[int, ...]]]:
        """Return the traits of a network with the neurons that carry each."""
        try:
            graph = TraitReader.s_Graph(genome)
            found = [(trait, TraitReader.s_Match(graph, trait)) for trait in traits]
            return [(trait, neurons) for trait, neurons in found if neurons is not None]
        except Exception:
            raise
        finally:
            pass
