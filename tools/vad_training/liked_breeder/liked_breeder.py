"""Keeps liked networks alive in a NEAT run and lets them grow."""

import copy
import random
from collections.abc import Callable
from typing import Any

from tools.vad_training.child_mutation import ChildMutation
from tools.vad_training.liked_network import LikedNetwork


class LikedBreeder:
    """While a like counts, its network stays unchanged and a share of the children is its own.

    Those children never lose neurons or links: weights change, links are added, or a neuron is
    added. Half of them come from the liked network, half from its best living descendants, so good
    changes add up. Everything competes normally; nothing gets a better score for being liked.
    The state lives on neat's reproduction settings, so checkpoints carry it.
    """

    STATE: str = "guided_liked"
    SHARE: str = "liked_share"
    KEEP: str = "liked_keep"
    PARENTS: int = 10
    STEP: float = 0.2
    PART: float = 0.2

    def __init__(self, config: Any) -> None:
        """Pick up the likes stored in a checkpoint."""
        try:
            self.__m_config: Any = config
            for name, standard in ((self.STATE, {}), (self.SHARE, 0.05), (self.KEEP, 50)):
                if not hasattr(config, name):
                    setattr(config, name, standard)
        except Exception as exc:
            raise RuntimeError("Failed to initialize LikedBreeder") from exc
        finally:
            pass

    def __m_state(self) -> dict[str, dict[str, Any]]:
        """Return the likes by mark: genome, left (generations), family (living descendants)."""
        try:
            likes: dict[str, dict[str, Any]] = getattr(self.__m_config, self.STATE)
            return likes
        except Exception:
            raise
        finally:
            pass

    def m_like(self, liked: LikedNetwork) -> bool:
        """Start to prefer a network; one that is known already, even if its time is up, stays."""
        try:
            state = self.__m_state()
            if liked.m_mark in state:
                return False
            state[liked.m_mark] = {
                "genome": copy.deepcopy(liked.m_genome), "family": set(), "entered": False,
                "left": int(getattr(self.__m_config, self.KEEP)),
            }
            return True
        except Exception:
            raise
        finally:
            pass

    def m_forget(self, mark: str) -> bool:
        """End the preference; the network and its descendants live on if they are good enough."""
        try:
            return self.__m_state().pop(mark, None) is not None
        except Exception:
            raise
        finally:
            pass

    def m_is_used(self) -> bool:
        """Return True when a like has influenced this run and was not taken back."""
        try:
            return bool(self.__m_state())
        except Exception:
            return False
        finally:
            pass

    def m_is_family(self, key: int) -> bool:
        """Return True for a liked network and its descendants."""
        try:
            return any(key in like["family"] for like in self.__m_state().values())
        except Exception:
            return False
        finally:
            pass

    def m_report(self) -> dict[str, int]:
        """Return what the window shows: likes that count, generations left, living family."""
        try:
            likes = list(self.__m_state().values())
            counting = [like for like in likes if like["left"] > 0]
            return {
                "networks": len(counting),
                "left": max((like["left"] for like in counting), default=0),
                "family": len(set().union(*(like["family"] for like in likes))),
            }
        except Exception:
            return {"networks": 0, "left": 0, "family": 0}
        finally:
            pass

    def m_breed(
        self, breeding: Any, settings: Any, children: dict[int, Any], order: list[int],
        members: dict[int, Any], adopt: Callable[[Any, Any], Any],
    ) -> int:
        """Replace ordinary children (order: worst parents first); returns how many joined.

        members is the generation before, with its scores; breeding is neat's reproduction.
        """
        try:
            joined = 0
            likes = list(self.__m_state().values())
            counting = sum(1 for like in likes if like["left"] > 0)
            for like in likes:
                family = like["family"]
                if family:
                    family |= {key for key in children if key not in members
                               and set(breeding.ancestors.get(key, ())) & family}
                if like["left"] > 0 and order:
                    joined += self.__m_keep(breeding, settings, children, order, like, adopt)
                    share = getattr(self.__m_config, self.SHARE) * len(children) / counting
                    count = min(round(share), len(order) // 2)
                    parents = self.__m_parents(like, members)
                    for _ in range(count):
                        chosen = random.choice(parents) if parents and random.random() < 0.5 else (
                            like["genome"]
                        )
                        child = self.__m_child(chosen, settings, next(breeding.genome_indexer))
                        del children[order.pop(0)]
                        children[child.key] = child
                        breeding.ancestors[child.key] = (chosen.key,)
                        family.add(child.key)
                    joined += count
                    like["left"] -= 1
                family &= set(children)
            return joined
        except Exception:
            raise
        finally:
            pass

    def __m_keep(
        self, breeding: Any, settings: Any, children: dict[int, Any], order: list[int],
        like: dict[str, Any], adopt: Callable[[Any, Any], Any],
    ) -> int:
        """Make sure the liked network itself is in the next generation, unchanged."""
        try:
            genome = like["genome"]
            if not like["entered"]:  # it may come from another run: give it numbers of this one
                adopt(settings, genome)
                genome.key, genome.fitness = next(breeding.genome_indexer), None
                breeding.ancestors[genome.key] = ()
                like["entered"] = True
            like["family"].add(genome.key)
            if genome.key in children:
                return 0
            del children[order.pop(0)]
            children[genome.key] = genome
            return 1
        except Exception:
            raise
        finally:
            pass

    def __m_parents(self, like: dict[str, Any], members: dict[int, Any]) -> list[Any]:
        """Return the best descendants of the generation before."""
        try:
            own = like["genome"].key
            known = [members[key] for key in like["family"]
                     if key in members and key != own and members[key].fitness is not None]
            return sorted(known, key=lambda genome: -genome.fitness)[: self.PARENTS]
        except Exception:
            raise
        finally:
            pass

    def __m_child(self, parent: Any, settings: Any, key: int) -> Any:
        """Return a changed copy that has at least the parent's neurons and links."""
        try:
            child = copy.deepcopy(parent)
            child.key, child.fitness = key, None
            growth = random.random()
            ChildMutation(
                self.STEP, self.PART, links_on=growth < 0.3, add_neuron=growth > 0.7
            ).m_apply(child, settings)
            return child
        except Exception:
            raise
        finally:
            pass
