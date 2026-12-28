"""Puts the best network of all runs into every generation of a NEAT run."""

import copy
import random
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.champion_seeder.utils import Champion_Vary
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.mutation_drive import MutationDrive
from tools.vad_training.pair_breeder import PairBreeder


class LeaderBreeder:
    """Each generation gets one copy that is exactly the leading network and one changed copy.

    They compete like all others. A copy that lived on from the generation before counts. Which
    networks they are lives on neat's reproduction settings, so checkpoints carry it.
    """

    STATE: str = "guided_leaders"
    UNCHANGED: int = 1  # copies in a generation
    CHANGED: int = 1
    TRIES: int = 8
    STEP: float = 0.1  # change of all values when NEAT's own mutation changed nothing

    def __init__(self, config: Any) -> None:
        """Pick up the copies of a checkpoint."""
        try:
            self.__m_config: Any = config
            self.__m_mark: str = ""
            self.__m_genome: Any = None
            self.__m_settled: bool = False
            if not hasattr(config, self.STATE):
                setattr(config, self.STATE, [])
        except Exception as exc:
            raise RuntimeError("Failed to initialize LeaderBreeder") from exc
        finally:
            pass

    def m_follow(self, mark: str, genome: Any) -> bool:
        """Name the leading network for the next generation; True when it is a new one."""
        try:
            if genome is None or mark == self.__m_mark:
                return False
            self.__m_mark, self.__m_genome = mark, copy.deepcopy(genome)
            self.__m_settled = False
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_placed(self) -> list[int]:
        """Return the copies in this generation: the unchanged one, then the changed one."""
        try:
            return list(getattr(self.__m_config, self.STATE))
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_breed(
        self, breeding: Any, settings: Any, children: dict[int, Any], order: list[int],
        members: dict[int, Any],
    ) -> int:
        """Replace ordinary children (order: worst parents first); returns how many joined.

        members is the generation before; for the first generation it is empty.
        """
        try:
            setattr(self.__m_config, self.STATE, [])
            if self.__m_genome is None:
                return 0
            if not self.__m_settled:  # it may come from another run
                PairBreeder.s_Settle(
                    self.__m_genome, members, settings, breeding.innovation_tracker
                )
                self.__m_settled = True
            leader = self.__m_genome
            placed = self.__m_living(children, members)[: self.UNCHANGED]
            joined = -len(placed)
            for number in range(len(placed), self.UNCHANGED + self.CHANGED):
                child = copy.deepcopy(leader)
                if number >= self.UNCHANGED:
                    child = self.__m_changed(leader, settings)
                child.key, child.fitness = next(breeding.genome_indexer), None
                del children[self.__m_place(children, order, placed)]
                children[child.key] = child
                living = number >= self.UNCHANGED and placed[0] in members  # else no parent
                breeding.ancestors[child.key] = (placed[0],) if living else ()
                placed.append(child.key)
            setattr(self.__m_config, self.STATE, placed)
            return joined + len(placed)
        except Exception:
            raise
        finally:
            pass

    def __m_living(self, children: dict[int, Any], members: dict[int, Any]) -> list[int]:
        """Return the networks that lived on and are exactly the leading one."""
        try:
            leader, found = self.__m_genome, []
            mark = LikedNetwork.s_Mark(leader)
            for key, genome in children.items():
                alike = len(genome.nodes) == len(leader.nodes)
                if key in members and alike and LikedNetwork.s_Mark(genome) == mark:
                    found.append(key)
            return found
        except Exception:
            raise
        finally:
            pass

    def __m_place(
        self, children: dict[int, Any], order: list[int], placed: list[int]
    ) -> int:
        """Return the child that gives up its place; without ordinary ones any other."""
        try:
            while order:
                key = order.pop(0)
                if key in children and key not in placed:
                    return key
            return next(key for key in reversed(list(children)) if key not in placed)
        except StopIteration as exc:
            raise ValueError("the population is too small for the best network") from exc
        finally:
            pass

    def __m_changed(self, leader: Any, settings: Any) -> Any:
        """Return a copy that NEAT's own mutation has changed."""
        try:
            mark = LikedNetwork.s_Mark(leader)
            for _ in range(self.TRIES):
                child = copy.deepcopy(leader)
                MutationDrive.s_Forget(child)
                child.mutate(settings)
                if LikedNetwork.s_Mark(child) != mark:
                    return child
            child = copy.deepcopy(leader)
            dice = np.random.default_rng(random.getrandbits(32))
            Champion_Vary(child, self.STEP, dice)
            return child
        except Exception:
            raise
        finally:
            pass
