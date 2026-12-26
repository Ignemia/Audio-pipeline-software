"""What a network is worth for how close it comes to a goal."""

import math
from typing import Any

import numpy as np


class GoalPoints:
    """A network that is perfect in every goal has 5000 points, which the goals share.

    The curve of one goal was set by the user. A reached goal is 1000 parts, a perfect value 1200.
    Below the goal every step closer earns much: for a goal of 80 %, 50 % is worth 300 and 70 %
    850. Beyond it up to 200 more are earned on the way to 100 %, so that no value can make up
    for much. For other goals the same share of the way counts the same.
    """

    TOTAL: float = 5000.0
    # What a perfect value of each goal brings. The share of right answers sums up the others and
    # counts half. Other goals than these count like one of the first three.
    STANDARD: dict[str, float] = {"own": 1430.0, "others": 1430.0, "noise": 1430.0, "right": 710.0}
    REACHED: float = 1000.0
    WAY: tuple[float, ...] = (0.0, 0.625, 0.875, 1.0)  # share of the goal that is reached
    WORTH: tuple[float, ...] = (0.0, 300.0, 850.0, 1000.0)
    WAY_ON: tuple[float, ...] = (0.0, 0.3, 0.5, 0.8, 1.0)  # share from the goal to 100 %
    WORTH_ON: tuple[float, ...] = (0.0, 50.0, 100.0, 150.0, 200.0)
    MOST: float = REACHED + WORTH_ON[-1]
    MET: float = REACHED / MOST  # share of the points when every goal is exactly reached
    PERFECT: float = 100.0
    LEAST_WAY: float = 1e-9  # a goal of 100 % leaves nothing beyond it

    c_Split: dict[str, float] = dict(STANDARD)  # what the windows of this process show

    @staticmethod
    def s_Use(split: dict[str, float]) -> bool:
        """Show points by another split in this process; trainings have theirs in their rule."""
        try:
            GoalPoints.c_Split = {**GoalPoints.STANDARD, **split}
            return True
        except TypeError as exc:
            raise ValueError(f"no points: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Count(name: str) -> float:
        """Return what a perfect value of a goal brings before the sum is made 5000."""
        try:
            return GoalPoints.c_Split.get(name, GoalPoints.STANDARD["own"])
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Points(value: Any, goal: float) -> Any:
        """Return the parts for values in percent, a number or an array."""
        try:
            there = np.asarray(value, dtype=np.float64)
            below = np.interp(there / goal, GoalPoints.WAY, GoalPoints.WORTH)
            left = max(GoalPoints.LEAST_WAY, GoalPoints.PERFECT - goal)
            beyond = np.interp((there - goal) / left, GoalPoints.WAY_ON, GoalPoints.WORTH_ON)
            return np.where(there >= GoalPoints.PERFECT, GoalPoints.MOST, below + beyond)
        except (TypeError, ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"no points for {value} of {goal}: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Share(parts: list[tuple[Any, float, float]]) -> Any:
        """Return the points of (value, goal, count) as a share of the most there can be.

        Only the ratio of the counts matters. When none counts, all count the same.
        """
        try:
            total = sum(count for *_, count in parts)
            counts = [count / total if total > 0.0 else 1.0 / len(parts) for *_, count in parts]
            return sum(
                count * GoalPoints.s_Points(value, goal)
                for (value, goal, _), count in zip(parts, counts, strict=True)
            ) / GoalPoints.MOST
        except Exception as exc:
            raise ValueError(f"no share of the points: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Words(points: float, most: float) -> str:
        """Return points as text; they are rounded down, so a missed goal never looks reached."""
        try:
            return f"{math.floor(points + 1e-6):,} / {most:,.0f}"
        except (TypeError, ValueError):
            return ""
        finally:
            pass
