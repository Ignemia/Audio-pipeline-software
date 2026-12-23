"""Makes the next generation of GRUs from the best ones of the last."""

from itertools import combinations
from typing import Any

from tools.vad_training.champion_seeder.utils import Champion_Vary_Gru
from tools.vad_training.gru_child import GruChild
from tools.vad_training.gru_stack import GruStack
from tools.vad_training.gru_tailor import GruTailor
from tools.vad_training.teacher_judge import TeacherJudge


class GruRecombiner:
    """The best GRU stays as it is. The others are combinations of the best ones: averages of
    networks with the same shape, or two or three networks side by side as one GRU.

    Every combination is judged before it trains. Averaging and joining lower the error at once,
    which more training of the same GRU does not (measured 2026-12-23: 0.338 to 0.316 and 0.322).
    """

    WIDEST: int = 256  # units per layer; what is joined is cut to that
    PARENTS: int = 6
    SHARES: tuple[float, ...] = (0.25, 0.5, 0.75)
    CHANGES: tuple[float, ...] = (0.02, 0.05, 0.1)
    PER_FAMILY: int = 2  # so many children of the same parents at most

    def __init__(self, torch: Any, judge: TeacherJudge, sound: Any) -> None:
        """Bind the judge, and the sound on which the important units are found."""
        try:
            self.__m_torch: Any = torch
            self.__m_judge: TeacherJudge = judge
            self.__m_sound: Any = sound
        except Exception as exc:
            raise RuntimeError("Failed to initialize GruRecombiner") from exc
        finally:
            pass

    def m_breed(self, pool: list[GruChild], count: int, joins: bool = True) -> list[GruChild]:
        """Return the next generation, best first; joins=False keeps every network's size."""
        try:
            ranked = sorted(pool, key=lambda child: child.m_error)[: self.PARENTS]
            best = ranked[0]
            chosen = [GruChild(best.m_values, best.m_error, f"{best.m_origin}, unchanged",
                               best.m_parents)]
            found = sorted(self.__m_combine(ranked, joins), key=lambda child: child.m_error)
            for child in found:
                family = [other for other in chosen[1:] if other.m_parents == child.m_parents]
                known = any(other.m_way == child.m_way for other in family)
                if len(chosen) < count and len(family) < self.PER_FAMILY and not known:
                    chosen.append(child)
            for child in found + ranked[1:]:  # too few parents for that much variety
                if len(chosen) < count and child not in chosen:
                    chosen.append(child)
            return sorted(chosen[:count], key=lambda child: child.m_error)
        except Exception as exc:
            raise ValueError(f"the GRUs cannot be combined: {exc}") from exc
        finally:
            pass

    def __m_combine(self, ranked: list[GruChild], joins: bool) -> list[GruChild]:
        """Return every combination that is tried, judged."""
        try:
            torch, family = self.__m_torch, []
            for one, two in combinations(ranked, 2):
                names = tuple(sorted({one.m_origin, two.m_origin}))
                pair = " and ".join(names) if len(names) == 2 else f"two versions of {names[0]}"
                if GruStack.s_Widths(one.m_values) == GruStack.s_Widths(two.m_values):
                    for share in self.SHARES:
                        mean = GruTailor.s_Mean(one.m_values, two.m_values, share)
                        family.append(self.__m_child(mean, f"average of {pair}", names, "average"))
                if joins and len(names) == 2:
                    for share in self.SHARES:
                        both = GruTailor.s_Join(
                            torch, [one.m_values, two.m_values], (1.0 - share, share),
                            self.WIDEST, self.__m_sound,
                        )
                        family.append(self.__m_child(both, f"{pair} joined", names, "joined"))
            for trio in combinations(ranked, 3) if joins else ():
                names = tuple(sorted({child.m_origin for child in trio}))
                if len(names) == 3:
                    whole = GruTailor.s_Join(
                        torch, [child.m_values for child in trio], (1 / 3, 1 / 3, 1 / 3),
                        self.WIDEST, self.__m_sound,
                    )
                    text = f"{names[0]}, {names[1]} and {names[2]} joined"
                    family.append(self.__m_child(whole, text, names, "joined"))
            for step in self.CHANGES:
                varied = Champion_Vary_Gru(torch, ranked[0].m_values, step)
                name = ranked[0].m_origin
                family.append(self.__m_child(varied, f"{name}, changed", (name,), "changed"))
            return family
        except Exception:
            raise
        finally:
            pass

    def __m_child(
        self, values: dict[str, Any], origin: str, parents: tuple[str, ...], way: str
    ) -> GruChild:
        """Return a judged combination."""
        try:
            return GruChild(values, self.__m_judge.m_error(values), origin, parents, way)
        except Exception:
            raise
        finally:
            pass
