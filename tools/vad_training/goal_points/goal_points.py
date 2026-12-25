"""What a network is worth for how close it comes to a goal."""

import math
from typing import Any

import numpy as np


class GoalPoints:
    """A reached goal is worth 1000 points. Below it every step closer earns much, above it little.

    The curve was set by the user for a goal of 80 %: 50 % is worth 300, 70 % 850 and 88 % 1020.
    For other goals the same share of the way counts the same.
    """

    REACHED: float = 1000.0
    WAY: tuple[float, ...] = (0.0, 0.625, 0.875, 1.0)  # share of the goal that is reached
    WORTH: tuple[float, ...] = (0.0, 300.0, 850.0, 1000.0)
    EXTRA: float = 50.0  # most that anything beyond the goal can add
    EASE: float = 16.0  # percent points beyond the goal for the first 63 % of that

    @staticmethod
    def s_Points(value: Any, goal: float) -> Any:
        """Return the points for values in percent, a number or an array."""
        try:
            there = np.asarray(value, dtype=np.float64)
            below = np.interp(there / goal, GoalPoints.WAY, GoalPoints.WORTH)
            beyond = np.maximum(0.0, there - goal)
            return below + GoalPoints.EXTRA * (1.0 - np.exp(-beyond / GoalPoints.EASE))
        except (TypeError, ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"no points for {value} of {goal}: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Share(parts: list[tuple[Any, float]]) -> Any:
        """Return the points of (value, goal) pairs as a share of the most there can be."""
        try:
            most = len(parts) * (GoalPoints.REACHED + GoalPoints.EXTRA)
            return sum(GoalPoints.s_Points(value, goal) for value, goal in parts) / most
        except ZeroDivisionError as exc:
            raise ValueError("nothing is asked") from exc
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
