"""Builds the first networks of a run from the round before."""

import random
from collections.abc import Callable
from typing import Any

from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.round_recipe import RoundRecipe


class RoundFounders:
    """How networks are crossed, changed and copied is up to the method."""

    TOURNAMENT: int = 3
    BEST: int = 16

    def __init__(
        self, cross: Callable[[Any, Any], Any], mutate: Callable[[Any], Any],
        duplicate: Callable[[Any], Any], dice: random.Random,
    ) -> None:
        """Bind the method's own ways; cross takes the frame of the child first."""
        try:
            self.__m_cross: Callable[[Any, Any], Any] = cross
            self.__m_mutate: Callable[[Any], Any] = mutate
            self.__m_copy: Callable[[Any], Any] = duplicate
            self.__m_dice: random.Random = dice
        except Exception as exc:
            raise RuntimeError("Failed to initialize RoundFounders") from exc
        finally:
            pass

    def __m_fill(self, archive: Any, places: int) -> list[tuple[Any, Any]]:
        """Return the kept networks and their children; the archive says what stays random.

        At most half of the places are for the networks themselves. A parent is the best of
        TOURNAMENT that chance picks, so better ones have more children. Favoured networks stand
        first; most parents are picked among them alone. Every other child is changed as well. Only
        the first BEST, or all favoured ones, have an original here: they are protected.
        """
        try:
            networks = [genome for _, genome, _ in archive.m_networks]
            favoured, best = archive.m_first(), max(self.BEST, archive.m_first())

            def Parent() -> Any:
                """Pick one."""
                own = favoured and self.__m_dice.random() < archive.m_favour / 100.0
                places = range(favoured if own else len(networks))
                return networks[min(self.__m_dice.choices(places, k=self.TOURNAMENT))]

            room = round(places * (1.0 - archive.m_random / 100.0))
            made = [(self.__m_copy(genome), genome if place < best else None)
                    for place, genome in enumerate(networks[: max(1, room // 2)])]
            while len(made) < room:
                child = self.__m_child(Parent(), Parent(), False)
                made.append((self.__m_mutate(child) if len(made) % 2 else child, None))
            return made
        except Exception as exc:
            raise ValueError(f"the kept networks cannot breed: {exc}") from exc
        finally:
            pass

    def m_build(self, parents: RoundParents, places: int) -> list[tuple[Any, Any]]:
        """Return at most places pairs (network, its unchanged original or None).

        Unchanged networks come first. When not everything fits, every other row gives up the same
        share of its networks.
        """
        try:
            if parents.m_archive is not None:
                return self.__m_fill(parents.m_archive, places)
            whole = [(self.__m_copy(genome), genome) for genome in parents.m_unchanged()][:places]
            bred: list[tuple[Any, Any]] = []
            strangers = () if parents.m_base is not None else (parents.m_guest, *parents.m_guests)
            for first, second, children, enter, mutants in RoundRecipe.s_Rows(parents):
                if second is None and enter:
                    continue  # the unchanged ones
                fixed = any(second is guest for guest in strangers)
                for _ in range(children):
                    child = self.__m_child(first, second, fixed)
                    bred += [(child, None)] if enter else []
                    bred += [(self.__m_mutate(child), None) for _ in range(mutants)]
            room = places - len(whole)
            if len(bred) > room:
                bred = [bred[index * len(bred) // room] for index in range(room)]
            return whole + bred
        except Exception as exc:
            raise ValueError(f"no first networks: {exc}") from exc
        finally:
            pass

    def __m_child(self, first: Any, second: Any, fixed: bool) -> Any:
        """Return a copy, a cross, or a changed copy where a network would meet itself."""
        try:
            if second is None:
                return self.__m_copy(first)
            if first is second or LikedNetwork.s_Mark(first) == LikedNetwork.s_Mark(second):
                return self.__m_mutate(first)
            if not fixed and self.__m_dice.random() < 0.5:
                first, second = second, first
            return self.__m_cross(first, second)
        except Exception:
            raise
        finally:
            pass
