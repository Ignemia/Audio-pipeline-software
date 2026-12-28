"""Keeps the random small networks of a NEAT run useful: the best network takes their neurons."""

import random
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.pair_breeder import PairBreeder


class RandomPoolBreeder:
    """Random networks score far below grown ones, so most would die out before they breed.

    For the first generations a share of the children is therefore the winner of the generation
    plus a few neurons of a network from the random pool: one of its best, or a new one when the
    pool is empty. The state lives on neat's reproduction settings, so checkpoints carry it.
    """

    STATE: str = "random_pool"
    SHARE: str = "random_share"
    GENERATIONS: int = 20
    PARENTS: int = 20

    def __init__(self, config: Any) -> None:
        """Pick up the pool stored in a checkpoint."""
        try:
            self.__m_config: Any = config
            for name, standard in ((self.STATE, {"pool": set(), "left": 0}), (self.SHARE, 0.06)):
                if not hasattr(config, name):
                    setattr(config, name, standard)
        except Exception as exc:
            raise RuntimeError("Failed to initialize RandomPoolBreeder") from exc
        finally:
            pass

    def m_start(self, keys: set[int]) -> bool:
        """Name the random networks of the first generation."""
        try:
            setattr(self.__m_config, self.STATE, {"pool": set(keys), "left": self.GENERATIONS})
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_get_pool(self) -> set[int]:
        """Return the living networks that descend from random ones only."""
        try:
            return set(getattr(self.__m_config, self.STATE)["pool"])
        except Exception as exc:
            return AppLog.s_Handled(exc, set())
        finally:
            pass

    def m_breed(
        self, breeding: Any, config: Any, children: dict[int, Any], order: list[int],
        members: dict[int, Any],
    ) -> int:
        """Replace ordinary children (order: worst parents first); returns how many joined."""
        try:
            state = getattr(self.__m_config, self.STATE)
            if state["left"] <= 0:
                return 0
            state["left"] -= 1
            pool = state["pool"]
            pool |= {key for key in children if key not in members and breeding.ancestors.get(key)
                     and set(breeding.ancestors[key]) <= pool}
            ranked = sorted((m for m in members.values() if m.fitness is not None),
                            key=lambda genome: -genome.fitness)
            partners = [genome for genome in ranked if genome.key in pool][: self.PARENTS]
            wanted = round(getattr(self.__m_config, self.SHARE) * len(children))
            count = min(wanted, len(order) // 2) if ranked else 0
            for _ in range(count):
                partner = random.choice(partners) if partners else self.__m_fresh(config)
                child = PairBreeder.s_Extend(
                    ranked[0], partner, config.genome_config, breeding.innovation_tracker
                )
                child.key, child.fitness = next(breeding.genome_indexer), None
                del children[order.pop(0)]
                children[child.key] = child
                breeding.ancestors[child.key] = (ranked[0].key,)
            pool &= set(children)
            return count
        except Exception:
            raise
        finally:
            pass

    def __m_fresh(self, config: Any) -> Any:
        """Return a new random network."""
        try:
            genome = config.genome_type(0)
            genome.configure_new(config.genome_config)
            return genome
        except Exception:
            raise
        finally:
            pass
