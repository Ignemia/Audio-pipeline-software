"""Finds pieces that make the networks of a generation better or worse."""

from typing import Any

import numpy as np

from tools.vad_training.trait import Trait
from tools.vad_training.trait_reader import Graph, TraitReader

Links = tuple[tuple[int, int, int], ...]
Places = dict[int, list[tuple[int, ...]]]  # by network, the neurons that play those of the piece


class TraitFinder:
    """Lets pieces grow. It begins with single links and adds one link after another, wherever the
    networks that have the piece go on. After every step only the pieces stay whose networks do
    most clearly better or worse than all others; what follows from the size is taken out before.

    What is left must stand on its own. Networks in which the neurons of the piece have the same
    other links count as one, for they are copies of each other. And with the rest divided into
    groups by these other links, the piece must work the same way in every group. So it does not
    matter what its neurons are linked to besides, and a good ancestor alone makes no trait.
    """

    BEAM: int = 48  # pieces that grow on, half of them the better ones
    BEST: float = 0.25  # the share of the networks that counts as the best ones
    LIFT: float = 1.2  # how much more often a dominant piece is among them than elsewhere
    WEIGHT: float = 2.0  # power of the rank; more: the best networks count more
    LEAST: int = 8  # networks with and without it, and different surroundings
    GROUPS: int = 3  # of surroundings
    ALIKE: float = 0.7  # of the networks: two pieces that mostly come together are one trait
    COPIES: int = 2  # of a piece in one network that grow on
    PAIR: int = 2  # links; less is no structure

    def __init__(self, members: list[Any], quality: np.ndarray, job: str = "") -> None:
        """Read all networks; quality is without costs, more is better. job: look for what
        leads into the trait neuron of that job, not into the gate.
        """
        try:
            self.m_job: str = job
            goals = [TraitReader.s_Goal(member, job) for member in members]
            self.m_graphs: list[Graph] = [
                {} if goal is None else TraitReader.s_Graph(member, goal)
                for member, goal in zip(members, goals, strict=True)]
            ranks = TraitFinder.s_Ranks(quality)
            self.__m_best: np.ndarray = ranks > 1.0 - self.BEST
            values = ranks ** self.WEIGHT  # a few broken networks must not drown the rest
            neurons = np.array([len(graph) - (Trait.GATE in graph)
                                for graph in self.m_graphs], dtype=np.float64)
            links = np.array([len(member.connections) for member in members], dtype=np.float64)
            known = np.stack([np.ones(len(members)), neurons, np.log1p(links)], axis=1)
            rest = values - known @ np.linalg.lstsq(known, values, rcond=None)[0]
            self.__m_rest: np.ndarray = rest
            self.__m_spread: float = max(1e-12, float(rest.std()))
            self.__m_sum: float = float(rest.sum())
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize TraitFinder: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Ranks(quality: np.ndarray) -> np.ndarray:
        """Return where each network stands, 0 the worst to 1 the best; equal ones alike."""
        try:
            values = np.asarray(quality, dtype=np.float64)
            order = np.sort(values)
            places = (np.searchsorted(order, values, "left")
                      + np.searchsorted(order, values, "right") - 1) / 2.0
            return places / max(1, len(values) - 1)
        except Exception as exc:
            raise ValueError(f"the networks cannot be ranked: {exc}") from exc
        finally:
            pass

    def m_lift(self, places: Any) -> float:
        """Return how much more often these networks are among the best than any are."""
        try:
            if not places:
                return 0.0
            return float(self.__m_best[list(places)].mean()) / max(
                1e-9, float(self.__m_best.mean()))
        except Exception as exc:
            raise ValueError(f"the best ones cannot be counted: {exc}") from exc
        finally:
            pass

    def __m_test(self, have: list[int]) -> tuple[float, float]:
        """Return the effect of what these networks have, and how sure it is."""
        try:
            count, without = len(have), len(self.__m_rest) - len(have)
            if count < self.LEAST or without < self.LEAST:
                return 0.0, 0.0
            total = float(self.__m_rest[have].sum())
            effect = total / count - (self.__m_sum - total) / without
            return effect, effect / (self.__m_spread * (1.0 / count + 1.0 / without) ** 0.5)
        except Exception:
            raise
        finally:
            pass

    def __m_first(self) -> dict[Links, Places]:
        """Return every single link into a neuron that some network has."""
        try:
            found: dict[Links, Places] = {}
            for place, graph in enumerate(self.m_graphs):
                for key, (heard, _) in graph.items():
                    for source, sign in heard.items():
                        if key == Trait.GATE:  # heard by the trait neuron itself
                            links, own = ((source, Trait.GATE, sign),), ()
                        else:
                            links, own = (((source, 1, sign),), (key,)) if source < 0 else (
                                ((1, 2, sign),), (source, key))
                        found.setdefault(links, {}).setdefault(place, []).append(own)
            return found
        except Exception:
            raise
        finally:
            pass

    def __m_grown(self, links: Links, places: Places, most: int) -> dict[Links, Places]:
        """Return the pieces with one more link, most neurons at most."""
        try:
            known = {(source, target) for source, target, _ in links}
            made: dict[tuple[int, int, int], Places] = {}
            for place, copies in places.items():
                graph = self.m_graphs[place]
                for own in copies[: self.COPIES]:
                    names = {key: number for number, key in enumerate(own, 1)}
                    fresh = len(own) + 1
                    ends = [(Trait.GATE, Trait.GATE)] if Trait.GATE in graph else []
                    for key, number in (*ends, *names.items()):
                        heard, told = graph[key]
                        for other, sign in heard.items():
                            source = other if other < 0 else names.get(other, fresh)
                            if (source, number) in known or source == fresh and len(own) >= most:
                                continue
                            made.setdefault((source, number, sign), {}).setdefault(
                                place, []).append(own if source != fresh else (*own, other))
                        for other, sign in told.items():
                            target = Trait.GATE if other == Trait.GATE else names.get(other, fresh)
                            if (number, target) in known or target == fresh and len(own) >= most:
                                continue
                            made.setdefault((number, target, sign), {}).setdefault(
                                place, []).append(own if target != fresh else (*own, other))
            grown: dict[Links, Places] = {}
            for more, found in made.items():
                if len(found) < self.LEAST:
                    continue
                agreed, order = Trait.s_Sorted((*links, more))
                if agreed not in grown:  # else the same piece, grown another way
                    grown[agreed] = {place: [tuple(own[old - 1] for old in order) for own in copies]
                                     for place, copies in found.items()}
            return grown
        except Exception:
            raise
        finally:
            pass

    def __m_around(self, place: int, own: tuple[int, ...]) -> frozenset[tuple[int, int, int]]:
        """Return all links of the neurons of a piece: networks with the same ones are copies."""
        try:
            graph = self.m_graphs[place]
            keys = list(enumerate(own, 1)) or [(Trait.GATE, Trait.GATE)]
            return frozenset((number, other if other <= 0 else 1, sign)
                             for number, key in keys
                             for side in graph[key] for other, sign in side.items())
        except Exception:
            raise
        finally:
            pass

    def __m_alone(self, places: Places) -> tuple[float, float]:
        """Return effect and certainty when copies count once; (0, 0) when it depends on what is
        around the piece.
        """
        try:
            around: dict[frozenset[tuple[int, int, int]], list[int]] = {}
            for place, copies in places.items():
                around.setdefault(self.__m_around(place, copies[0]), []).append(place)
            count = len(around)
            if count < self.LEAST:
                return 0.0, 0.0
            order = sorted(around, key=lambda one: sorted(one))
            values = np.array([self.__m_rest[around[one]].mean() for one in order])
            have = [place for copies in around.values() for place in copies]
            without = len(self.__m_rest) - len(have)
            if without < self.LEAST:
                return 0.0, 0.0
            base = (self.__m_sum - float(self.__m_rest[have].sum())) / without
            effect = float(values.mean()) - base
            parts = [float(part.mean()) - base for part in np.array_split(values, self.GROUPS)]
            if any(part * effect <= 0.0 for part in parts):
                return 0.0, 0.0
            return effect, effect / (self.__m_spread * (1.0 / count + 1.0 / without) ** 0.5)
        except Exception as exc:
            raise ValueError(f"the surroundings cannot be compared: {exc}") from exc
        finally:
            pass

    def m_again(self, trait: Trait) -> tuple[float, float, dict[int, tuple[int, ...]]]:
        """Return effect, certainty and carriers of a known trait in this generation."""
        try:
            found = {place: own for place, graph in enumerate(self.m_graphs)
                     if (own := TraitReader.s_Match(graph, trait)) is not None}
            effect, sure = self.__m_alone({place: [own] for place, own in found.items()})
            if effect > 0.0 and self.m_lift(found) < 1.0:
                return -effect, -sure, found  # the best ones do without it
            return effect, sure, found
        except Exception:
            raise
        finally:
            pass

    def m_find(
        self, most_links: int, most_neurons: int, sure: float, generation: int
    ) -> list[tuple[Trait, dict[int, tuple[int, ...]]]]:
        """Return the pieces that are clear enough with their carriers, clearest first."""
        try:
            pieces, seen = self.__m_first(), dict[Links, tuple[float, Places]]()
            for size in range(1, max(self.PAIR, most_links) + 1):
                rated = sorted(((self.__m_test(list(places))[1], links)
                                for links, places in pieces.items()), key=lambda one: one[0])
                half = self.BEAM // 2
                best = {links: certain for certain, links in (*rated[:half], *rated[-half:])
                        if certain}
                if size >= self.PAIR:
                    seen.update({links: (certain, pieces[links]) for links, certain in best.items()
                                 if abs(certain) >= sure})
                if size == most_links:
                    break
                grown: dict[Links, Places] = {}
                for links in best:
                    grown.update(self.__m_grown(links, pieces[links], most_neurons))
                pieces = grown
            found: list[tuple[Trait, dict[int, tuple[int, ...]]]] = []
            alone = [(*self.__m_alone(places), links, places)
                     for links, (_, places) in seen.items()]
            for effect, certain, links, places in sorted(alone, key=lambda one: -abs(one[1])):
                if abs(certain) < sure:
                    break
                if effect > 0.0 and self.m_lift(places) < self.LIFT:
                    continue  # better than the failures, but not what the best ones have
                if any(self.s_IsAlike(places, other) for _, other in found):
                    continue
                found.append((Trait(
                    links, effect, certain, generation, generation,
                    len(places) / len(self.m_graphs), self.m_job),
                    {place: copies[0] for place, copies in places.items()}))
            return found
        except Exception as exc:
            raise ValueError(f"no traits: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_IsAlike(first: Any, second: Any) -> bool:
        """Return whether two pieces are mostly in the same networks."""
        try:
            both = len(first.keys() & second.keys())
            return both > TraitFinder.ALIKE * len(first.keys() | second.keys())
        except Exception:
            raise
        finally:
            pass
