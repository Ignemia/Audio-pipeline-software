"""Wider GRUs with fresh units while the error of the GRUs stands still."""

import random
from collections.abc import Callable
from typing import Any

from tools.vad_training.champion_seeder.utils import Champion_Grow_Gru, Champion_Vary_Gru
from tools.vad_training.gru_child import GruChild
from tools.vad_training.gru_recombiner import GruRecombiner
from tools.vad_training.gru_stack import GruStack
from tools.vad_training.gru_tailor import GruTailor
from tools.vad_training.teacher_judge import TeacherJudge


class GruSurge:
    """After some generations without a lower error, wider GRUs join the next one.

    The best stays as it is. Every cross of the next generation gets many fresh units. In the
    generation after, the best such newcomer is bred with the best one, half way in width, and the
    other crosses get fresh units again, more of them. At the widest allowed, the units that matter
    least are replaced instead. A lower error ends it. get hands out the GRU settings.
    """

    WAY: str = "wider"  # how a newcomer was made
    BEST_SAYS: float = 0.75  # how much the better parent says in a child of best and newcomer

    def __init__(self, torch: Any, judge: TeacherJudge, sound: Any, seed: int) -> None:
        """Bind the judge, the sound on which the important units are found, and the dice."""
        try:
            self.__m_torch: Any = torch
            self.__m_judge: TeacherJudge = judge
            self.__m_sound: Any = sound
            self.__m_dice: random.Random = random.Random(seed)
            self.__m_best: float = float("inf")
            self.__m_stale: int = 0
            self.__m_new: set[str] = set()  # the runs that train a newcomer now
        except Exception as exc:
            raise RuntimeError("Failed to initialize GruSurge") from exc
        finally:
            pass

    def m_note(self, handed: dict[str, GruChild]) -> bool:
        """Remember which run got which network for the generation that starts."""
        try:
            self.__m_new = {name for name, child in handed.items() if child.m_way == self.WAY}
            return True
        except Exception:
            raise
        finally:
            pass

    def m_next(
        self, pool: list[GruChild], bred: list[GruChild], get: Callable[[str], float]
    ) -> list[GruChild]:
        """Return the next generation: as bred, or with newcomers while the error stands still.

        pool is the generation that ended, bred the combinations of it, best first.
        """
        try:
            wave = self.__m_tell(min(child.m_error for child in pool), get)
            last = [child for child in pool if child.m_origin in self.__m_new]
            self.__m_new = set()
            if not bred or not (wave or last):
                return bred
            best = next((child for child in bred if child.m_way == GruRecombiner.KEPT), bred[0])
            crosses = [child for child in bred if child is not best]
            chosen = [best]
            if last and crosses:
                chosen.append(self.__m_bred(best, min(last, key=lambda child: child.m_error)))
            rest = crosses[: len(bred) - len(chosen)]
            return chosen + [self.__m_wider(child, wave, get) if wave else child for child in rest]
        except Exception as exc:
            raise ValueError(f"no wider GRUs: {exc}") from exc
        finally:
            pass

    def __m_tell(self, error: float, get: Callable[[str], float]) -> int:
        """Take the lowest error of a generation; returns the wave to add, 0 for none."""
        try:
            better = error < self.__m_best * (1.0 - get("grow_gain") / 100.0)
            self.__m_best = min(self.__m_best, error)
            self.__m_stale = 0 if better else self.__m_stale + 1
            after = int(get("grow_after"))
            over = self.__m_stale - after
            return 0 if not after or over < 0 else over % int(get("grow_waves")) + 1
        except Exception:
            raise
        finally:
            pass

    def __m_bred(self, front: GruChild, newcomer: GruChild) -> GruChild:
        """Return the child of the best and the best newcomer."""
        try:
            better, other = sorted((front, newcomer), key=lambda child: child.m_error)
            widths = [max(GruStack.s_Widths(child.m_values)) for child in (better, other)]
            values = GruTailor.s_Join(
                self.__m_torch, [better.m_values, other.m_values],
                (self.BEST_SAYS, 1.0 - self.BEST_SAYS), (sum(widths) + 1) // 2, self.__m_sound,
            )
            names = (front.m_origin, newcomer.m_origin)
            origin = f"{names[0]} bred with the newcomer of {names[1]}"
            return GruChild(values, self.__m_judge.m_error(values), origin, names, "bred")
        except Exception:
            raise
        finally:
            pass

    def __m_wider(self, child: GruChild, wave: int, get: Callable[[str], float]) -> GruChild:
        """Return a cross with many fresh units and changed values, more with every wave."""
        try:
            torch, values = self.__m_torch, child.m_values
            widths, step = GruStack.s_Widths(values), int(get("grow_units"))
            more = self.__m_dice.randint(wave * step, (wave + 1) * step)
            units = max(max(widths), min(int(get("grow_most")), max(widths) + more))
            kept = max(1, min(min(widths), units - more))  # less than all at the widest
            base = GruTailor.s_Cut(torch, values, kept, self.__m_sound)
            grown = Champion_Grow_Gru(torch, base, units, len(widths))
            if grown is None:
                raise ValueError("the GRU cannot get more units")
            shake = self.__m_dice.uniform(0.0, get("grow_shake")) / 100.0
            varied = Champion_Vary_Gru(torch, grown, shake)
            device = values["head"]["bias"].device
            made = {**varied, **{
                part: {name: value.to(device) for name, value in varied[part].items()}
                for part in ("gru", "head")}}
            origin = f"{child.m_origin}, {units - kept} new units, {units} wide"
            return GruChild(made, self.__m_judge.m_error(made), origin, child.m_parents, self.WAY)
        except Exception:
            raise
        finally:
            pass
