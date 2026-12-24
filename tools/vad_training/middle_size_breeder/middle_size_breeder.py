"""Children of two networks of different size: half way between them, wired like the better one."""

import copy
import pickle
import random
from collections.abc import Callable
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.neuron_mutation import NeuronMutation


class MiddleSizeBreeder:
    """Parents with 14 and 28 neurons get a child with 21; links are counted the same way.

    The better parent is the frame. Missing neurons come from the other parent, but each is wired
    like the neuron of the frame that it resembles most. Neurons and links above the middle are
    taken away, weakest first. A link that the other parent has too keeps its trained strength.
    """

    STRENGTH: float = 0.5  # of a taken link into the frame, which was trained without it

    def __init__(
        self, dice: random.Random, number: Callable[[int, int], int] | None = None
    ) -> None:
        """Bind the chance; number hands out a new link's innovation number."""
        try:
            self.__m_dice: random.Random = dice
            self.__m_number: Callable[[int, int], int] | None = number
            self.__m_neurons: NeuronMutation = NeuronMutation(dice, lambda: 0)
        except Exception as exc:
            raise RuntimeError("Failed to initialize MiddleSizeBreeder") from exc
        finally:
            pass

    def m_cross(self, first: Any, second: Any) -> Any:
        """Return a child of two networks of one run, where a number is the same neuron in both."""
        try:
            fitter, other = (first, second) if first.fitness >= second.fitness else (second, first)
            child = pickle.loads(pickle.dumps(fitter))  # our own object
            child.fitness = None
            self.__m_blend(child, other)
            self.m_fit(child, other, self.m_goal(fitter, other))
            return child
        except Exception as exc:
            raise ValueError(f"networks cannot be crossed: {exc}") from exc
        finally:
            pass

    def m_goal(self, first: Any, second: Any) -> tuple[int, int]:
        """Return the hidden neurons and links half way; the dice decide about a half."""
        try:
            sizes = zip(self.s_Size(first), self.s_Size(second), strict=True)
            neurons, links = ((one + two + self.__m_dice.randint(0, 1)) // 2 for one, two in sizes)
            return neurons, links
        except Exception:
            raise
        finally:
            pass

    def m_fit(
        self, child: Any, other: Any, goal: tuple[int, int], shared: set[int] | None = None,
        least: int = 0,
    ) -> bool:
        """Bring a child with the shape of the frame to this many hidden neurons and links.

        shared are the neurons both have; without it all with the same number. The other parent
        gives at least so many neurons, also when the frame then has to lose some.
        """
        try:
            if shared is None:
                shared = {key for key in self.s_Hidden(other) if key in child.nodes}
            missing = max(least, goal[0] - len(self.s_Hidden(child)))
            fresh = self.__m_bring(child, other, shared, missing)
            known = shared | fresh
            self.__m_drop(child, known, len(self.s_Hidden(child)) - goal[0])
            surplus = self.s_Size(child)[1] - goal[1]
            if surplus > 0:
                new = {ends for ends in child.connections if fresh & set(ends)}
                self.__m_cut(child, new - set(other.connections), surplus)
            elif surplus < 0:
                self.__m_fill(child, other, known, fresh, -surplus)
            return True
        except Exception as exc:
            raise ValueError(f"no size half way: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Size(genome: Any) -> tuple[int, int]:
        """Return the hidden neurons and the links in use."""
        try:
            return (sum(key >= N.OUTPUT_COUNT for key in genome.nodes),
                    sum(bool(link.enabled) for link in genome.connections.values()))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Hidden(genome: Any) -> list[int]:
        """Return the numbers of the hidden neurons."""
        try:
            return [key for key in genome.nodes if key >= N.OUTPUT_COUNT]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Weight(link: Any) -> float:
        """Return how much a link matters: its largest strength."""
        try:
            return max(abs(link.weight), *map(abs, GeneGates.s_Of(link)))
        except Exception:
            raise
        finally:
            pass

    def __m_blend(self, child: Any, other: Any) -> bool:
        """Take about half of the neurons both have from the other one; the shape stays."""
        try:
            for key, node in child.nodes.items():
                twin = other.nodes.get(key)
                if twin is None or self.__m_dice.random() < 0.5:
                    continue
                # a neuron is taken whole: its inputs were trained to work together
                node.bias, node.time_constant = twin.bias, twin.time_constant
                GeneGates.s_TakeBias(node, twin)
                for link in (link for ends, link in child.connections.items() if ends[1] == key):
                    known = other.connections.get(link.key)
                    if known is not None:
                        link.weight = known.weight
                        GeneGates.s_Take(link, known)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_take(self, child: Any, link: Any, ends: tuple[int, int], fresh: set[int]) -> bool:
        """Copy a link of the other parent; into the frame it speaks at half strength."""
        try:
            new = copy.copy(link)
            new.key, new.enabled = ends, True
            if ends[1] not in fresh:
                new.weight *= self.STRENGTH
                GeneGates.s_Change(new, lambda value: value * self.STRENGTH)
            if self.__m_number is not None:
                new.innovation = self.__m_number(*ends)
            child.connections[ends] = new
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_new(self, child: Any, ends: tuple[int, int], strength: float) -> bool:
        """Add an untrained link."""
        try:
            self.__m_neurons.m_link(child, ends[0], ends[1], strength)
            if self.__m_number is not None:
                child.connections[ends].innovation = self.__m_number(*ends)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_bring(self, child: Any, other: Any, shared: set[int], count: int) -> set[int]:
        """Bring neurons of the other parent, wired like the frame; returns their numbers."""
        try:
            frame = self.s_Hidden(child)
            wiring: dict[int, list[tuple[int, int]]] = {key: [] for key in frame}
            for ends, link in child.connections.items():
                for key in {end for end in ends if end in wiring and link.enabled}:
                    wiring[key].append(ends)
            plan = getattr(child, "layer_plan", None) or {}
            theirs = getattr(other, "layer_plan", None) or {}
            deepest = max(plan.values(), default=0)
            free = [key for key in self.s_Hidden(other) if key not in child.nodes]
            fresh: set[int] = set()
            for key in self.__m_dice.sample(free, max(0, min(count, len(free)))):
                place = min(deepest, theirs.get(key, 0))
                near = {key, *shared, *fresh}
                own = {ends: link for ends, link in other.connections.items()
                       if key in ends and link.enabled
                       and all(end < N.OUTPUT_COUNT or end in near for end in ends)}
                models = [model for model in frame if not plan or plan.get(model, 0) == place]
                shapes = [[(key if source == model else source, key if target == model else target)
                           for source, target in wiring[model]] for model in models]
                self.__m_dice.shuffle(shapes)
                child.nodes[key] = copy.copy(other.nodes[key])
                fresh.add(key)
                if plan:
                    child.layer_plan[key] = place
                for ends in max(shapes, key=lambda shape: sum(e in own for e in shape), default=[]):
                    if ends in own:
                        self.__m_take(child, own[ends], ends, fresh)
                        continue
                    heard = NeuronMutation.STRENGTH if ends[1] == key else NeuronMutation.WHISPER
                    self.__m_new(child, ends, heard)
            return fresh
        except Exception:
            raise
        finally:
            pass

    def __m_drop(self, child: Any, known: set[int], count: int) -> int:
        """Remove neurons, first those only the frame has, the least heard first.

        A layer keeps its last neuron, and an output its last link.
        """
        try:
            kept: set[int] = set()
            gone = 0
            while gone < count:
                heard = dict.fromkeys(self.s_Hidden(child), 0.0)
                for (source, target), link in child.connections.items():
                    if source in heard and source != target and link.enabled:
                        heard[source] += self.s_Weight(link)
                places = list((getattr(child, "layer_plan", None) or {}).items())
                room = {key for key in heard if key not in kept and not any(
                    key == own and sum(place == depth for _, depth in places) < 2
                    for own, place in places
                )}
                if not room:
                    break
                weakest = min(room, key=lambda key: (key in known, heard[key]))
                if NetworkSimplifier.s_Drop(child, {weakest}):
                    gone += 1
                else:
                    kept.add(weakest)
            return gone
        except Exception:
            raise
        finally:
            pass

    def __m_cut(self, child: Any, untrained: set[tuple[int, int]], count: int) -> int:
        """Remove untrained, then the weakest links; no neuron loses its last way in or out."""
        try:
            into: dict[int, int] = {}
            out: dict[int, int] = {}
            links = [(ends, link) for ends, link in child.connections.items() if link.enabled]
            for (source, target), _ in links:
                if source != target:
                    into[target] = into.get(target, 0) + 1
                    out[source] = out.get(source, 0) + 1
            gone = 0
            links.sort(key=lambda pair: (pair[0] not in untrained, self.s_Weight(pair[1])))
            for (source, target), _ in links:
                if gone == count:
                    break
                last = into.get(target, 0) < 2 or (source >= 0 and out.get(source, 0) < 2)
                if target == N.OPEN or (source != target and last):
                    continue
                del child.connections[(source, target)]
                gone += 1
                if source != target:
                    into[target] -= 1
                    out[source] -= 1
            return gone
        except Exception:
            raise
        finally:
            pass

    def __m_fill(
        self, child: Any, other: Any, known: set[int], fresh: set[int], count: int
    ) -> int:
        """Take the other parent's strongest links, those of the brought neurons first.

        When it has too few, new weak links make up the rest. Outputs and bands the frame does not
        use stay unused (formants 4 and 5).
        """
        try:
            bands, driven = LayerDepthBuilder.s_Bands(child), LayerDepthBuilder.s_Driven(child)
            alive = known & set(child.nodes)
            ends_in, ends_out = {*bands, *alive}, {*driven, *alive}
            wanted = [
                (not fresh & set(ends), -self.s_Weight(link), ends, link)
                for ends, link in other.connections.items()
                if link.enabled and ends[0] in ends_in and ends[1] in ends_out
                and ends not in child.connections
            ]
            for _, _, ends, link in sorted(wanted, key=lambda row: row[:3])[:count]:
                self.__m_take(child, link, ends, fresh)
            hidden = self.s_Hidden(child)
            free = [(source, target) for source in (*bands, *hidden)
                    for target in (*hidden, *driven) if (source, target) not in child.connections]
            rest = min(len(free), max(0, count - len(wanted)))
            for ends in self.__m_dice.sample(free, rest):
                self.__m_new(child, ends, NeuronMutation.WHISPER)
            return min(count, len(wanted)) + rest
        except Exception:
            raise
        finally:
            pass
