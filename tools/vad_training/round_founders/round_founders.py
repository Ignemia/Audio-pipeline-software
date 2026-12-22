"""Builds the first networks of a run from the round before."""

import random
from collections.abc import Callable
from typing import Any

from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.round_recipe import RoundRecipe


class RoundFounders:
    """How networks are crossed, changed and copied is up to the method."""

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

    def m_build(self, parents: RoundParents, places: int) -> list[tuple[Any, Any]]:
        """Return at most places pairs (network, its unchanged original or None).

        Unchanged networks come first. When not everything fits, every other row gives up the same
        share of its networks.
        """
        try:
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
