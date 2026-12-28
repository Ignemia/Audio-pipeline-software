"""What a network gets on top for reaching several goals at the same time."""

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from tools.app_log import AppLog


@dataclass(frozen=True)
class GoalRewards:
    """Points for one, two, three and all goals reached at once, each the whole reward.

    More goals never bring less. All goals of a network always bring the last reward, whether
    they are three, as for the noise network, or six, as for a combined one; what lies between is
    taken in proportion.
    """

    m_points: tuple[float, ...] = (0.0, 0.0, 0.0, 0.0)

    USUAL = (700.0, 1500.0, 3000.0, 5000.0)  # set by the user; a perfect network has 10,000
    MOST = 10000.0  # points for one of them
    EXACT = 1e-6  # percent by which a reached goal may look missed after rounding

    def __post_init__(self) -> bool:
        """Refuse what cannot be used."""
        try:
            if len(self.m_points) != len(self.USUAL) or not all(
                math.isfinite(points) and 0.0 <= points <= self.MOST for points in self.m_points
            ):
                raise ValueError(f"every reward must be from 0 to {self.MOST:,.0f} points")
            if list(self.m_points) != sorted(self.m_points):
                raise ValueError("more goals cannot bring less")
            return True
        except TypeError as exc:
            raise ValueError(f"these are no rewards: {exc}") from exc
        finally:
            pass

    def m_most(self) -> float:
        """Return the reward for all goals."""
        try:
            return self.m_points[-1]
        except Exception:
            raise
        finally:
            pass

    def m_given(self, parts: list[tuple[Any, float, float]]) -> Any:
        """Return the reward for (value, goal, count), for one network or an array."""
        try:
            reached = sum(np.asarray(value, dtype=np.float64) >= goal - self.EXACT
                          for value, goal, _ in parts)
            place = np.asarray(reached, dtype=np.int64) * len(self.m_points) // len(parts)
            return np.asarray((0.0, *self.m_points))[place]
        except (TypeError, ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"no reward: {exc}") from exc
        finally:
            pass

    def m_typed(self, place: int, points: float) -> "GoalRewards":
        """Return the rewards with one set exactly; others in its way are moved along."""
        try:
            return GoalRewards(tuple(
                points if other == place else (max if other > place else min)(known, points)
                for other, known in enumerate(self.m_points)))
        except Exception:
            raise
        finally:
            pass

    def m_to_list(self) -> list[float]:
        """Return the points for a file."""
        try:
            return list(self.m_points)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromList(raw: Any) -> "GoalRewards":
        """Return the rewards of a file; without usable ones there are none."""
        try:
            return GoalRewards(tuple(float(points) for points in raw))
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, GoalRewards())
        finally:
            pass
