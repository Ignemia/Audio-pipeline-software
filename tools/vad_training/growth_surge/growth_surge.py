"""Tries much larger networks while the rating of a run stands still."""

import pickle
import random
from collections.abc import Callable
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.middle_size_breeder import MiddleSizeBreeder
from tools.vad_training.neuron_mutation import NeuronMutation
from tools.vad_training.population_evaluator.utils import Population_Trained_Values


class GrowthSurge:
    """After some generations without a better rating, large new networks join.

    They are copies of the front runner with many new neurons. In the next generation the best of
    them are bred with the front runner (the children are half way in size, MiddleSizeBreeder) and
    the rest make way for new ones that are larger still.
    A better rating ends it. Both HYBRID and NEAT use it; get hands out their settings.
    """

    MARK: str = "surge"  # on a large newcomer: the wave it came with
    GAIN: float = 1e-6  # of the rating that counts as better
    HEADROOM: int = 1000  # trained values left free, so that growing never passes the limit
    NAMES: tuple[str, ...] = (
        "grow_after", "grow_neurons", "grow_waves", "grow_share", "grow_parents",
        "grow_children", "grow_strength", "new_at_once", "new_links",
    )

    def __init__(self, dice: random.Random | None = None) -> None:
        """Start without any history."""
        try:
            self.__m_dice: random.Random = dice or random.Random()
            self.__m_best: float = float("-inf")
            self.__m_stale: int = 0
            self.__m_wave: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize GrowthSurge") from exc
        finally:
            pass

    def m_tell(self, rating: float, get: Callable[[str], float]) -> int:
        """Take the run's rating after a generation; returns the wave to add, 0 for none."""
        try:
            better = rating > self.__m_best + self.GAIN
            self.__m_best = max(self.__m_best, rating)
            self.__m_stale = 0 if better else self.__m_stale + 1
            after = int(get("grow_after"))
            over = self.__m_stale - after
            waits = not after or over < 0
            self.__m_wave = 0 if waits else over % int(get("grow_waves")) + 1
            return self.__m_wave
        except Exception:
            raise
        finally:
            pass

    def m_breed(
        self, ranked: list[Any], size: int, new_key: Callable[[Any], int],
        get: Callable[[str], float], prepare: Callable[[Any, tuple[Any, ...]], Any],
    ) -> tuple[list[Any], list[Any]]:
        """Return the newcomers that drop out, and what joins the next population of this size.

        ranked is the last generation, best first. prepare numbers and names a joining network.
        """
        try:
            last = [genome for genome in ranked if getattr(genome, self.MARK, 0)]
            front = next((g for g in ranked if not getattr(g, self.MARK, 0)), ranked[0])
            chosen = last[: int(get("grow_parents"))]
            fresh: list[Any] = []
            pairs = MiddleSizeBreeder(self.__m_dice)
            for parent in chosen:
                for _ in range(int(get("grow_children"))):
                    child = pairs.m_cross(parent, front)
                    setattr(child, self.MARK, 0)
                    fresh.append(prepare(child, (parent, front)))
            if self.__m_wave:
                for _ in range(max(1, round(get("grow_share") * size / 100.0))):
                    newcomer = self.__m_grown(front, new_key, get)
                    setattr(newcomer, self.MARK, self.__m_wave)
                    fresh.append(prepare(newcomer, (front,)))
            for genome in last:
                setattr(genome, self.MARK, 0)
            return last[len(chosen):], fresh[: max(0, size - 1)]
        except Exception as exc:
            raise ValueError(f"no larger networks: {exc}") from exc
        finally:
            pass

    def __m_copy(self, genome: Any) -> Any:
        """Return an unmarked copy that has no fitness yet."""
        try:
            child = pickle.loads(pickle.dumps(genome))  # our own object
            child.fitness = None
            setattr(child, self.MARK, 0)
            return child
        except Exception:
            raise
        finally:
            pass

    def __m_grown(
        self, front: Any, new_key: Callable[[Any], int], get: Callable[[str], float]
    ) -> Any:
        """Return the front runner with many new neurons, more with every wave."""
        try:
            child = self.__m_copy(front)
            plan = getattr(child, "layer_plan", None) or {}  # NEAT's own neurons have no layer
            child.layer_plan = {
                key: plan.get(key, 0) for key in child.nodes if key >= N.OUTPUT_COUNT
            }
            step = int(get("grow_neurons"))
            more = self.__m_dice.randint(self.__m_wave * step, (self.__m_wave + 1) * step)
            goal = min(K.MAX_NEURONS, len(child.nodes) + more)
            mutation = NeuronMutation(self.__m_dice, lambda: new_key(child))
            share, strength = get("new_links") / 100.0, get("grow_strength")
            while (len(child.nodes) < goal
                   and Population_Trained_Values(child) < K.MAX_TRAINED_VALUES - self.HEADROOM):
                most = min(int(get("new_at_once")), goal - len(child.nodes))
                mutation.m_add(child, most, share, strength)
            return child
        except Exception:
            raise
        finally:
            pass
