"""A piece of a network that others can have too, and what it does to them."""

from dataclasses import dataclass, replace
from itertools import permutations
from typing import Any


@dataclass(frozen=True)
class Trait:
    """Links between inputs, some neurons without fixed numbers, and the gate. An end of a link is
    -1, -2, ... for an input, 0 for the gate, and 1, 2, ... for the neurons of the trait.

    The sign of a link is told as if every neuron pushed the gate open: a neuron that shuts it is
    turned round with all its links. So +1 means more open and -1 more shut, and the same piece
    is recognised in every network, however it is wired around it.

    Networks with a dominant trait do better than others, with a recessive one worse.
    """

    m_links: tuple[tuple[int, int, int], ...]  # (source, target, sign), as s_Sorted makes them
    m_effect: float = 0.0  # quality with it less quality without it, as a share of all points
    m_sure: float = 0.0  # how many times the effect is larger than chance would make it
    m_found: int = 0  # generation
    m_seen: int = 0  # the last generation in which a network had it
    m_share: float = 0.0  # of the networks that have it now
    m_job: str = ""  # the trait neuron that it leads into, see AnswerNeurons; "": the gate
    m_misses: int = 0  # generations in a row in which it gave no advantage
    m_weights: tuple[float, ...] = ()  # strength of each link, in the best network with it
    m_nodes: tuple[tuple[float, float, float], ...] = ()  # bias, memory, way to the end

    DOMINANT = "D"
    RECESSIVE = "R"
    GATE = 0

    @staticmethod
    def s_Sorted(links: Any) -> tuple[tuple[tuple[int, int, int], ...], tuple[int, ...]]:
        """Return links with their neurons numbered in the one agreed way, and the old number of
        each new one.
        """
        try:
            links = [tuple(link) for link in links]
            count = max((end for source, target, _ in links for end in (source, target)), default=0)
            best: tuple[Any, tuple[int, ...]] | None = None
            for order in permutations(range(1, count + 1)):
                names = {old: new for new, old in enumerate(order, 1)}
                made = tuple(sorted((names.get(source, source), names.get(target, target), sign)
                                    for source, target, sign in links))
                if best is None or made < best[0]:
                    best = made, order
            if best is None:
                raise ValueError("no links")
            return best
        except TypeError as exc:
            raise ValueError(f"no links: {exc}") from exc
        finally:
            pass

    def m_neurons(self) -> int:
        """Return how many neurons it has."""
        try:
            return max(end for source, target, _ in self.m_links for end in (source, target))
        except Exception:
            raise
        finally:
            pass

    def m_wanted(self) -> dict[int, set[int]]:
        """Return the inputs from 0, with the signs that are asked of each."""
        try:
            wanted: dict[int, set[int]] = {}
            for source, _, sign in self.m_links:
                if source < 0:
                    wanted.setdefault(-source - 1, set()).add(sign)
            return wanted
        except Exception:
            raise
        finally:
            pass

    def m_label(self) -> str:
        """Return D or R."""
        try:
            return self.DOMINANT if self.m_effect > 0.0 else self.RECESSIVE
        except Exception:
            raise
        finally:
            pass

    def m_key(self) -> str:
        """Return a text that is the same only for the same piece."""
        try:
            links = " ".join(f"{source}>{target}{'+' if sign > 0 else '-'}"
                             for source, target, sign in self.m_links)
            return f"{self.m_job} {links}" if self.m_job else links
        except Exception:
            raise
        finally:
            pass

    def m_is_against(self, other: "Trait") -> bool:
        """Return whether both want only the opposite from the same input."""
        try:
            theirs = other.m_wanted()
            return self.m_job == other.m_job and any(
                place in theirs and not signs & theirs[place]
                for place, signs in self.m_wanted().items())
        except Exception:
            raise
        finally:
            pass

    def m_changed(self, **values: Any) -> "Trait":
        """Return the same piece with other numbers."""
        try:
            return replace(self, **values)
        except Exception:
            raise
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return the values for a file."""
        try:
            return {"links": [list(one) for one in self.m_links], "effect": self.m_effect,
                    "sure": self.m_sure, "found": self.m_found, "seen": self.m_seen,
                    "share": self.m_share, "label": self.m_label(), "job": self.m_job,
                    "misses": self.m_misses, "weights": list(self.m_weights),
                    "nodes": [list(one) for one in self.m_nodes]}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: dict[str, Any]) -> "Trait":
        """Return a stored trait; raises ValueError when it is damaged."""
        try:
            links = Trait.s_Sorted([(int(source), int(target), 1 if sign > 0 else -1)
                                    for source, target, sign in raw["links"]])[0]
            return Trait(links, float(raw.get("effect", 0.0)), float(raw.get("sure", 0.0)),
                         int(raw.get("found", 0)), int(raw.get("seen", 0)),
                         float(raw.get("share", 0.0)), str(raw.get("job", "")),
                         int(raw.get("misses", 0)),
                         tuple(float(one) for one in raw.get("weights", ())),
                         tuple((float(bias), float(memory), float(way))
                               for bias, memory, way in raw.get("nodes", ())))
        except (KeyError, TypeError) as exc:
            raise ValueError(f"not a trait: {exc}") from exc
        finally:
            pass
