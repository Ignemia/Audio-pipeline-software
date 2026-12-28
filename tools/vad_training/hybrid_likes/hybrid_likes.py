"""The networks a user likes in a HYBRID run: each stays in the population and has children."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.liked_network import LikedNetwork


class HybridLikes:
    """While a like counts, its network is never dropped and a share of the children is its own.

    It still trains with the others, so its values get better; its number stays the same. Half of
    its children have the best network of the generation as their second parent. Nothing gets a
    better score. The state is saved with the population.
    """

    LEAST: int = 2  # children per network and generation

    def __init__(self, folder: Path) -> None:
        """Bind the run's folder: a network liked in this run keeps its neuron numbers."""
        try:
            self.__m_folder: str = str(Path(folder).resolve())
            self.__m_state: dict[str, dict[str, Any]] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize HybridLikes") from exc
        finally:
            pass

    def m_get_state(self) -> dict[str, dict[str, Any]]:
        """Return everything that has to survive a pause."""
        try:
            return self.__m_state
        except Exception as exc:
            return AppLog.s_Handled(exc, {})
        finally:
            pass

    def m_set_state(self, state: dict[str, dict[str, Any]]) -> bool:
        """Go on with a saved state."""
        try:
            self.__m_state = dict(state)
            return bool(self.__m_state)
        except (TypeError, ValueError) as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_like(self, liked: LikedNetwork, generations: int) -> bool:
        """Start to prefer a network; one that is known already stays as it is."""
        try:
            if liked.m_mark in self.__m_state:
                return False
            place = getattr(liked, "m_folder", "")
            self.__m_state[liked.m_mark] = {
                "genome": liked.m_genome, "key": None, "family": set(), "left": generations,
                "own": bool(place) and str(Path(place).resolve()) == self.__m_folder,
            }
            return True
        except Exception as exc:
            raise ValueError(f"network cannot be liked: {exc}") from exc
        finally:
            pass

    def m_forget(self, mark: str) -> bool:
        """End the preference; the network and its children live on if they are good enough."""
        try:
            return self.__m_state.pop(mark, None) is not None
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_is_family(self, key: int) -> bool:
        """True for a liked network and its descendants."""
        try:
            return any(key in like["family"] for like in self.__m_state.values())
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_report(self) -> dict[str, int]:
        """Return what the window shows: likes that count, generations left, living family."""
        try:
            likes = list(self.__m_state.values())
            counting = [like for like in likes if like["left"] > 0]
            return {
                "networks": len(counting),
                "left": max((like["left"] for like in counting), default=0),
                "family": len(set().union(*(like["family"] for like in likes))),
            }
        except Exception as exc:
            return AppLog.s_Handled(exc, {"networks": 0, "left": 0, "family": 0})
        finally:
            pass

    def m_breed(
        self, trained: list[Any], count: int, enter: Callable[[Any, bool], Any],
        breed: Callable[[Any, Any], Any],
    ) -> list[Any]:
        """Return the liked networks and their new children, for a generation of count networks.

        trained is the generation before, best first. enter(network, from this run) prepares a
        network that joins now; breed(network, other or None) makes a child.
        """
        try:
            made: list[Any] = []
            counting = [like for like in self.__m_state.values() if like["left"] > 0]
            for like in counting:
                own = next((g for g in trained if g.key == like["key"]), None)
                if own is None:
                    own = enter(like["genome"], like["own"])
                    like["key"] = own.key
                    like["family"].add(own.key)
                made.append(own)
                other = next((g for g in trained if g.key != own.key), None)
                for number in range(max(self.LEAST, count // len(counting))):
                    child = breed(own, other if number % 2 == 0 else None)
                    like["family"].add(child.key)
                    made.append(child)
                like["left"] -= 1
            return made
        except Exception as exc:
            raise ValueError(f"liked networks cannot breed: {exc}") from exc
        finally:
            pass

    def m_follow(self, family: list[Any]) -> bool:
        """Add new descendants and drop dead ones."""
        try:
            living = {genome.key for genome in family}
            for like in self.__m_state.values():
                like["family"] |= {
                    genome.key for genome in family
                    if set(getattr(genome, "parents", ())) & like["family"]
                }
                like["family"] &= living
            return True
        except Exception as exc:
            raise ValueError(f"liked networks cannot be followed: {exc}") from exc
        finally:
            pass
