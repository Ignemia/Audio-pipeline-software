"""Forces liked and inserted networks into the breeding of a NEAT run."""

import copy
import random
from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.child_mutation import ChildMutation
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.pair_breeder import PairBreeder


class LikedBreeder:
    """While a like counts, its network stays unchanged and a share of the children is its own.

    Half of those children have two parents, the liked network and the winner of the generation;
    the others grow from the liked network or its best living descendants: weights change, links or
    a neuron are added. A network inserted by hand breeds in the same way for a while, but is not
    kept alive for it. Everything competes normally; nothing gets a better score.
    The state lives on neat's reproduction settings, so checkpoints carry it.
    """

    STATE: str = "guided_liked"
    SHARE: str = "liked_share"
    KEEP: str = "liked_keep"
    PARENTS: int = 10
    LEAST: int = 4  # children per network and generation
    INSERTED: int = 10  # generations that an inserted network breeds, or as long as protected
    STEP: float = 0.2
    PART: float = 0.2

    def __init__(self, config: Any) -> None:
        """Pick up the likes stored in a checkpoint."""
        try:
            self.__m_config: Any = config
            for name, standard in ((self.STATE, {}), (self.SHARE, 0.12), (self.KEEP, 48)):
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

    def m_like(self, liked: LikedNetwork, member: Any = None) -> bool:
        """Start to prefer a network; one that is known already, even if its time is up, stays.

        member is the same network when it is in the population already.
        """
        try:
            state = self.__m_state()
            if liked.m_mark in state:
                return False
            state[liked.m_mark] = {
                "genome": copy.deepcopy(liked.m_genome) if member is None else member,
                "family": set() if member is None else {member.key},
                "entered": member is not None,
                "liked": True,
                "left": int(getattr(self.__m_config, self.KEEP)),
            }
            return True
        except Exception:
            raise
        finally:
            pass

    def m_insert(self, genome: Any, generations: int) -> bool:
        """Let a network that was just inserted by hand breed; inserting it again starts anew."""
        try:
            state, mark = self.__m_state(), LikedNetwork.s_Mark(genome)
            if mark in state and state[mark]["liked"]:
                return False
            state[mark] = {
                "genome": copy.deepcopy(genome), "family": {genome.key}, "entered": True,
                "liked": False, "left": max(self.INSERTED, generations),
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
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_is_family(self, key: int) -> bool:
        """Return True for a liked network and its descendants."""
        try:
            return any(key in like["family"] and like["liked"]
                       for like in self.__m_state().values())
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_report(self) -> dict[str, int]:
        """Return what the window shows: likes that count, generations left, living family."""
        try:
            likes = [like for like in self.__m_state().values() if like["liked"]]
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
                    if not like["entered"]:  # it may come from another run
                        PairBreeder.s_Settle(
                            like["genome"], members, settings, breeding.innovation_tracker
                        )
                    if like["liked"]:
                        joined += self.__m_keep(breeding, settings, children, order, like, adopt)
                    share = getattr(self.__m_config, self.SHARE) * len(children) / counting
                    count = min(max(self.LEAST, round(share)), len(order) // 2)
                    for child, parents in self.__m_offspring(
                        like, members, breeding, settings, count
                    ):
                        child.key, child.fitness = next(breeding.genome_indexer), None
                        del children[order.pop(0)]
                        children[child.key] = child
                        breeding.ancestors[child.key] = parents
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

    def __m_offspring(
        self, like: dict[str, Any], members: dict[int, Any], breeding: Any, settings: Any,
        count: int,
    ) -> list[tuple[Any, tuple[int, ...]]]:
        """Return new children with the numbers of their parents."""
        try:
            own, children = like["genome"], []
            mark = LikedNetwork.s_Mark(own)
            ranked = sorted((m for m in members.values() if m.fitness is not None),
                            key=lambda genome: -genome.fitness)
            winner = next((m for m in ranked if LikedNetwork.s_Mark(m) != mark), None)
            descendants = self.__m_parents(like, members)
            for number in range(count):
                if winner is not None and number % 2 == 0:  # in turn each gives the frame
                    pair = (own, winner) if number % 4 == 0 else (winner, own)
                    child = PairBreeder.s_Cross(*pair, breeding.innovation_tracker)
                    if number >= self.LEAST:  # the first ones are pure mixtures
                        ChildMutation(self.STEP, self.PART).m_apply(child, settings)
                    children.append((child, (own.key, winner.key)))
                    continue
                parent = random.choice(descendants) if descendants and number % 4 == 3 else own
                children.append((self.__m_child(parent, settings), (parent.key,)))
            return children
        except Exception:
            raise
        finally:
            pass

    def __m_child(self, parent: Any, settings: Any) -> Any:
        """Return a changed copy that has at least the parent's neurons and links."""
        try:
            child = copy.deepcopy(parent)
            growth = random.random()
            ChildMutation(
                self.STEP, self.PART, links_on=growth < 0.3, add_neuron=growth > 0.7
            ).m_apply(child, settings)
            return child
        except Exception:
            raise
        finally:
            pass
