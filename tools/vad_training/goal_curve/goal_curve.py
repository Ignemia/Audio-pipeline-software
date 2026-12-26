"""What a value is worth on its way to a goal, and from there to 100 %."""

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

STANDARD: tuple[tuple[float, float], ...] = (
    (0.0, 0.0), (0.625, 30.0), (0.875, 85.0), (1.0, 100.0),
    (1.3, 105.0), (1.5, 110.0), (1.8, 115.0), (2.0, 120.0),
)


@dataclass(frozen=True)
class GoalCurve:
    """Points (way, worth), joined by straight lines. Way 0 to 1 is the way to the goal, 1 to 2
    the one from the goal to 100 %. Worth is in percent of what the reached goal is worth.

    The standard was set by the user: for a goal of 80 %, 50 % is worth 30 and 70 % 85. Beyond
    the goal, 100 % is worth 120, so that no value can make up for much.
    """

    m_points: tuple[tuple[float, float], ...] = STANDARD

    GOAL = (1.0, 100.0)  # this point never moves
    PERFECT = 2.0  # way of the last point
    MOST = 150.0  # worth that a perfect value can have
    GAP = 0.02  # of the way, between two points
    FULL = 100.0  # percent
    LEAST = 1e-9  # a goal of 100 % leaves no way beyond it

    def __post_init__(self) -> bool:
        """Refuse what is no rising curve through the goal."""
        try:
            ways, worths = zip(*self.m_points, strict=True)
            rising = all(a < b for a, b in zip(ways, ways[1:], strict=False)) and all(
                a <= b for a, b in zip(worths, worths[1:], strict=False))
            if (not rising or self.GOAL not in self.m_points or self.m_points[0] != (0.0, 0.0)
                    or ways[-1] != self.PERFECT or worths[-1] > self.MOST):
                raise ValueError("the curve must rise from 0 through the goal to 100 %")
            return True
        except (TypeError, IndexError) as exc:
            raise ValueError(f"this is no curve: {exc}") from exc
        finally:
            pass

    def m_share(self, value: Any, goal: float) -> Any:
        """Return the worth of values in percent, a number or an array; 1 is a perfect value."""
        try:
            there = np.asarray(value, dtype=np.float64)
            beyond = (there - goal) / max(self.LEAST, self.FULL - goal)
            way = np.where(there <= goal, there / goal, 1.0 + beyond)
            way = np.where(there >= self.FULL, self.PERFECT, way)
            ways, worths = zip(*self.m_points, strict=True)
            return np.interp(way, ways, worths) / worths[-1]
        except (TypeError, ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"no worth for {value} of {goal}: {exc}") from exc
        finally:
            pass

    def m_met(self) -> float:
        """Return the share that a goal which is just reached is worth."""
        try:
            return self.GOAL[1] / self.m_points[-1][1]
        except Exception:
            raise
        finally:
            pass

    def m_is_fixed(self, place: int) -> bool:
        """True for the start and the goal; the last point only moves up and down."""
        try:
            return place == 0 or self.m_points[place] == self.GOAL
        except IndexError:
            return True
        finally:
            pass

    def m_moved(self, place: int, way: float, worth: float) -> "GoalCurve":
        """Return the curve with a point as near to another place as its neighbours allow."""
        try:
            points = list(self.m_points)
            if self.m_is_fixed(place):
                return self
            before = points[place - 1]
            if place == len(points) - 1:
                points[place] = (self.PERFECT, float(min(self.MOST, max(before[1], worth))))
            else:
                after = points[place + 1]
                points[place] = (
                    round(min(after[0] - self.GAP, max(before[0] + self.GAP, way)), 3),
                    float(min(after[1], max(before[1], worth))),
                )
            return GoalCurve(tuple(points))
        except Exception as exc:
            raise ValueError(f"the point cannot be moved: {exc}") from exc
        finally:
            pass

    def m_typed(self, place: int, way: float, worth: float) -> "GoalCurve":
        """Return the curve with a point exactly there; points in its way are pushed along.

        Nothing crosses the goal: what is asked beyond that is refused.
        """
        try:
            goal = self.m_points.index(self.GOAL)
            beyond, last = place > goal, len(self.m_points) - 1
            low, high = (self.GOAL[0], self.PERFECT) if beyond else (0.0, self.GOAL[0])
            least, most = (self.GOAL[1], self.MOST) if beyond else (0.0, self.GOAL[1])
            first, end = (goal, last) if beyond else (0, goal)
            if self.m_is_fixed(place) or not math.isfinite(way) or not math.isfinite(worth):
                raise ValueError("Type a number.")
            if not least <= worth <= most:
                raise ValueError(f"It must be from 0 to {most - least:g} %.")
            nearest, farthest = low + self.GAP * (place - first), high - self.GAP * (end - place)
            if place != last and not nearest - self.LEAST <= way <= farthest + self.LEAST:
                raise ValueError(f"It must be from {self.FULL * (nearest - low):g} to "
                                 f"{self.FULL * (farthest - low):g} %.")
            points = list(self.m_points)
            points[place] = (self.PERFECT if place == last else round(way, 3), float(worth))
            for other in range(place + 1, end):
                points[other] = (round(max(points[other][0], points[other - 1][0] + self.GAP), 3),
                                 points[other][1])
            for other in range(place - 1, first, -1):
                points[other] = (round(min(points[other][0], points[other + 1][0] - self.GAP), 3),
                                 points[other][1])
            for other in range(first + 1, end + 1 if beyond else end):
                known = points[other]
                push = max if other > place else min
                points[other] = known[0], push(known[1], float(worth))
            return GoalCurve(tuple(points))
        except (IndexError, TypeError) as exc:
            raise ValueError(f"the point cannot be moved: {exc}") from exc
        finally:
            pass

    def m_to_list(self) -> list[list[float]]:
        """Return the points for a file."""
        try:
            return [list(point) for point in self.m_points]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromList(raw: Any) -> "GoalCurve":
        """Return the curve of a file; without a usable one the standard."""
        try:
            return GoalCurve(tuple((float(way), float(worth)) for way, worth in raw))
        except (TypeError, ValueError):
            return GoalCurve()
        finally:
            pass
