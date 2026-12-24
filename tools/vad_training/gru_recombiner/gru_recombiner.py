"""Makes the next generation of GRUs from the best ones of the last."""

from itertools import combinations
from typing import Any

from tools.vad_training.champion_seeder.utils import Champion_Vary_Gru
from tools.vad_training.gru_child import GruChild
from tools.vad_training.gru_stack import GruStack
from tools.vad_training.gru_tailor import GruTailor
from tools.vad_training.teacher_judge import TeacherJudge


class GruRecombiner:
    """The best GRU stays as it is. Every other one is a cross of two different GRUs.

    A cross is an average (same shape) or both side by side as one GRU, whichever starts better.
    Which two are crossed goes by who has been a parent least, so that every GRU passes something
    on; judged only before training, the best one alone would win every place (measured in rounds 7
    to 10 on 2026-12-24). Networks of different width give a child half way between them.
    """

    KEPT: str = "kept"  # how the unchanged best one was made
    WIDEST: int = 256  # units per layer of equal parents side by side; wider parents keep theirs
    PARENTS: int = 6
    SHARES: tuple[float, ...] = (0.25, 0.5, 0.75)
    CHANGES: tuple[float, ...] = (0.02, 0.05, 0.1)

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
        """Return the next generation, best first; joins=False keeps every network's size.

        With too few different GRUs for that many crosses, changed copies of the best fill up.
        """
        try:
            parents = self.__m_parents(pool)
            chosen = [self.__m_keep(parents[0])]
            crosses = [
                min(found, key=lambda child: child.m_error)
                for found in (self.__m_pair(one, two, joins)
                              for one, two in combinations(parents, 2)) if found
            ]
            used = dict.fromkeys((parent.m_origin for parent in parents), 0)
            used[parents[0].m_origin] = 1
            while len(chosen) < count and crosses:
                child = min(crosses, key=lambda one: (
                    sum(used[name] for name in one.m_parents), one.m_error
                ))
                crosses.remove(child)
                chosen.append(child)
                for name in child.m_parents:
                    used[name] += 1
            while len(chosen) < count:
                step = self.CHANGES[len(chosen) % len(self.CHANGES)]
                chosen.append(self.__m_changed(parents[0], step))
            return sorted(chosen[:count], key=lambda child: child.m_error)
        except Exception as exc:
            raise ValueError(f"the GRUs cannot be combined: {exc}") from exc
        finally:
            pass

    def m_final(self, pool: list[GruChild], joins: bool = True) -> GruChild:
        """Return the best of everything, for after the last generation: it trains no more."""
        try:
            parents = self.__m_parents(pool)
            found = [self.__m_keep(parents[0])]
            ranked = sorted(pool, key=lambda child: child.m_error)[: self.PARENTS]
            for one, two in combinations(ranked, 2):
                found += self.__m_pair(one, two, joins)
            for trio in combinations(parents, 3) if joins else ():
                names = tuple(sorted(child.m_origin for child in trio))
                widths = [max(GruStack.s_Widths(child.m_values)) for child in trio]
                alike = len(set(widths)) == 1
                whole = GruTailor.s_Join(
                    self.__m_torch, [child.m_values for child in trio], (1 / 3, 1 / 3, 1 / 3),
                    max(self.WIDEST, *widths) if alike else round(sum(widths) / 3),
                    self.__m_sound,
                )
                text = f"{names[0]}, {names[1]} and {names[2]} joined"
                found.append(self.__m_child(whole, text, names, "joined"))
            found += [self.__m_changed(parents[0], step) for step in self.CHANGES]
            return min(found, key=lambda child: child.m_error)
        except Exception as exc:
            raise ValueError(f"the GRUs cannot be combined: {exc}") from exc
        finally:
            pass

    def __m_parents(self, pool: list[GruChild]) -> list[GruChild]:
        """Return the best version of every GRU, best first."""
        try:
            found: dict[str, GruChild] = {}
            for child in sorted(pool, key=lambda one: one.m_error):
                found.setdefault(child.m_origin, child)
            return list(found.values())[: self.PARENTS]
        except Exception:
            raise
        finally:
            pass

    def __m_keep(self, best: GruChild) -> GruChild:
        """Return the best one as it is."""
        try:
            return GruChild(best.m_values, best.m_error, f"{best.m_origin}, unchanged",
                            best.m_parents, self.KEPT)
        except Exception:
            raise
        finally:
            pass

    def __m_changed(self, best: GruChild, step: float) -> GruChild:
        """Return a slightly changed copy of the best one."""
        try:
            varied = Champion_Vary_Gru(self.__m_torch, best.m_values, step)
            name = best.m_origin
            return self.__m_child(varied, f"{name}, changed", (name,), "changed")
        except Exception:
            raise
        finally:
            pass

    def __m_pair(self, one: GruChild, two: GruChild, joins: bool) -> list[GruChild]:
        """Return every way to cross these two, judged."""
        try:
            torch, family = self.__m_torch, []
            names = tuple(sorted({one.m_origin, two.m_origin}))
            pair = " and ".join(names) if len(names) == 2 else f"two versions of {names[0]}"
            if GruStack.s_Widths(one.m_values) == GruStack.s_Widths(two.m_values):
                for share in self.SHARES:
                    mean = GruTailor.s_Mean(one.m_values, two.m_values, share)
                    family.append(self.__m_child(mean, f"average of {pair}", names, "average"))
            if joins and len(names) == 2:
                widths = [max(GruStack.s_Widths(part.m_values)) for part in (one, two)]
                alike = widths[0] == widths[1]
                widest = max(self.WIDEST, *widths) if alike else (sum(widths) + 1) // 2
                for share in self.SHARES:
                    both = GruTailor.s_Join(
                        torch, [one.m_values, two.m_values], (1.0 - share, share), widest,
                        self.__m_sound,
                    )
                    family.append(self.__m_child(both, f"{pair} joined", names, "joined"))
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
