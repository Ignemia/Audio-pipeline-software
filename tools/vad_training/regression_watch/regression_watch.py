"""Lets a GRU break things: it goes back only after a large setback that lasts."""

import random
from typing import Any

from tools.app_log import AppLog


class RegressionWatch:
    """A check is bad when its error is far above the best one. The first bad check starts the
    watch; when all following checks of the watch are bad too, the GRU goes back.

    Every stretch between two returns leaves its best version behind. Returns go to one of the
    five best of them, chosen by chance, so the search does not circle around one network.
    A GRU that lets too much noise through ("loud") has less time and is changed more strongly.
    """

    VERSIONS: int = 5
    WEAKEST: float = 0.05
    STRONGEST: float = 0.5
    LOUD_CHECKS: int = 8  # so many loud checks in a row are allowed
    LOUD_WEAKEST: float = 0.25

    def __init__(self, worse: float, checks: int, seed: int) -> None:
        """Bind how much worse is bad (0.25: a quarter) and how many further checks decide."""
        try:
            self.__m_worse: float = worse
            self.__m_checks: int = checks
            self.__m_dice: random.Random = random.Random(seed)
            self.__m_versions: list[tuple[float, Any]] = []
            self.__m_own: float = float("inf")
            self.__m_bad: int = 0
            self.__m_loud: int = 0
            self.__m_count: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize RegressionWatch") from exc
        finally:
            pass

    def m_is_new(self, error: float) -> bool:
        """True when this version should be kept: the best since the last return."""
        try:
            return error < self.__m_own
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_keep(self, error: float, version: Any) -> bool:
        """Keep the version instead of the one this stretch had before."""
        try:
            if self.__m_own < float("inf"):
                self.__m_versions.pop()
            self.__m_versions.append((error, version))
            self.__m_own = error
            return True
        except Exception:
            raise
        finally:
            pass

    def m_see(self, error: float, loud: bool = False) -> bool:
        """Take note of a check; True when it is time to go back."""
        try:
            best = min((known for known, _ in self.__m_versions), default=float("inf"))
            bad = not error <= best * (1.0 + self.__m_worse)
            self.__m_bad = self.__m_bad + 1 if bad and self.__m_versions else 0
            self.__m_loud = self.__m_loud + 1 if loud and self.__m_versions else 0
            return self.__m_bad > self.__m_checks or self.__m_loud > self.LOUD_CHECKS
        except Exception:
            raise
        finally:
            pass

    def m_back(self) -> tuple[Any, float]:
        """Return a version to go on from and how strongly to change it."""
        try:
            ranked = sorted(self.__m_versions, key=lambda entry: entry[0])[: self.VERSIONS]
            self.__m_versions = ranked
            weakest = self.LOUD_WEAKEST if self.__m_loud > self.LOUD_CHECKS else self.WEAKEST
            self.__m_own, self.__m_bad, self.__m_loud = float("inf"), 0, 0
            self.__m_count += 1
            strength = self.__m_dice.uniform(weakest, self.STRONGEST)
            return self.__m_dice.choice(ranked)[1], strength
        except Exception as exc:
            raise ValueError(f"no version to go back to: {exc}") from exc
        finally:
            pass

    def m_get_count(self) -> int:
        """Return how often it went back."""
        try:
            return self.__m_count
        except Exception as exc:
            return AppLog.s_Handled(exc, 0)
        finally:
            pass
