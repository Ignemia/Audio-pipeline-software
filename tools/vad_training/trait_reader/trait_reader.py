"""Reads a network as a graph of signs, and finds traits in it."""

from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.answer_neurons import AnswerNeurons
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
    def s_Jobs(genome: Any) -> tuple[str, ...]:
        """Return the jobs of the trait neurons of a network; ("",) when it has none."""
        try:
            return AnswerNeurons.ROLES[: len(getattr(genome, "answers", ()))] or ("",)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Goal(genome: Any, job: str) -> int | None:
        """Return where a trait of a job ends in a network: its trait neuron, or the gate.

        None: the network has no neuron for that job.
        """
        try:
            if not job:
                return N.OPEN
            keys = getattr(genome, "answers", ())
            place = AnswerNeurons.ROLES.index(job)
            return keys[place] if place < len(keys) and keys[place] in genome.nodes else None
        except ValueError:
            return None
        finally:
            pass

    @staticmethod
    def s_Influence(genome: Any, goal: int = N.OPEN) -> dict[int, float]:
        """Return how a neuron moves the goal: all its ways there, added up.

        The goal is the gate, or a trait neuron; then the trait neurons are not followed.
        """
        try:
            apart = () if goal == N.OPEN else getattr(genome, "answers", ())
            ahead: dict[int, list[tuple[int, float]]] = {
                key: [] for key in genome.nodes if key >= N.OUTPUT_COUNT and key not in apart}
            for (source, target), link in genome.connections.items():
                if link.enabled and source in ahead and source != target:
                    ahead[source].append((target, link.weight))
            moved = dict.fromkeys(ahead, 0.0)
            for _ in range(TraitReader.STEPS):
                moved = {key: sum(weight * (1.0 if target == goal else moved.get(target, 0.0))
                                  for target, weight in links) for key, links in ahead.items()}
            return moved
        except Exception as exc:
            raise ValueError(f"the ways to the output cannot be followed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Graph(genome: Any, goal: int = N.OPEN) -> Graph:
        """Return for every neuron (heard, spoken to), both by the other end; inputs are negative
        and the goal is Trait.GATE. A trait neuron as goal is in the graph too, with what it
        hears from inputs.
        """
        try:
            turned = {key: 1 if way > 0.0 else -1
                      for key, way in TraitReader.s_Influence(genome, goal).items() if way}
            graph: Graph = {key: ({}, {}) for key in turned}
            if goal != N.OPEN:
                graph[Trait.GATE] = ({}, {})
            heard: dict[int, list[tuple[float, int, int]]] = {key: [] for key in graph}
            for (source, target), link in genome.connections.items():
                if not link.enabled or not link.weight or source == target:
                    continue
                sign = 1 if link.weight > 0.0 else -1
                if target == goal and source in turned:
                    graph[source][1][Trait.GATE] = sign * turned[source]
                elif target == goal and goal != N.OPEN and source < 0:
                    heard[Trait.GATE].append((abs(link.weight), source, sign))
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

        Whatever else these neurons are linked to does not matter. The graph is that of the
        goal of the trait's job.
        """
        try:
            count = trait.m_neurons()
            wanted: list[list[tuple[int, int, int]]] = [[] for _ in range(count + 1)]
            for source, target, sign in trait.m_links:  # looked at once both ends are chosen
                wanted[max(source, target, Trait.GATE)].append((source, target, sign))
            into = graph.get(Trait.GATE, ({}, {}))[0]  # what the trait neuron hears
            if any(into.get(source) != sign for source, _, sign in wanted[Trait.GATE]):
                return None

            def Extend(chosen: tuple[int, ...]) -> tuple[int, ...] | None:
                """Choose the next neuron."""
                place = len(chosen) + 1
                if place > count:
                    return chosen
                for key in graph:
                    if key in chosen or key == Trait.GATE:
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
    def s_Sample(genome: Any, trait: Trait, neurons: tuple[int, ...]) -> Trait:
        """Return the trait with the strengths and neurons it has in a network that has it, so
        that it can be built into another one. Every neuron is told as if it pushed to the end.
        """
        try:
            goal = TraitReader.s_Goal(genome, trait.m_job)
            if goal is None:
                return trait
            ways, weights = TraitReader.s_Influence(genome, goal), []
            for source, target, _ in trait.m_links:
                ends = (source if source < 0 else neurons[source - 1],
                        neurons[target - 1] if target else goal)
                weights.append(abs(float(genome.connections[ends].weight)))
            nodes = tuple((
                float(genome.nodes[key].bias) * (1.0 if ways[key] > 0.0 else -1.0),
                float(getattr(genome.nodes[key], "time_constant", 1.0)), abs(float(ways[key])))
                for key in neurons)
            return trait.m_changed(m_weights=tuple(weights), m_nodes=nodes)
        except (KeyError, IndexError):
            return trait  # the network does not have all of it
        finally:
            pass

    @staticmethod
    def s_Of(genome: Any, traits: list[Trait]) -> list[tuple[Trait, tuple[int, ...]]]:
        """Return the traits of a network with the neurons that carry each, the trait neuron
        that it leads into included.
        """
        try:
            graphs: dict[int, Graph] = {}
            found = []
            for trait in traits:
                goal = TraitReader.s_Goal(genome, trait.m_job)
                if goal is None:
                    continue
                if goal not in graphs:
                    graphs[goal] = TraitReader.s_Graph(genome, goal)
                neurons = TraitReader.s_Match(graphs[goal], trait)
                if neurons is not None:
                    found.append((trait, neurons + ((goal,) if trait.m_job else ())))
            return found
        except Exception:
            raise
        finally:
            pass
