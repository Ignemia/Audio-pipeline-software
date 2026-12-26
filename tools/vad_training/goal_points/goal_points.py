"""How the goals share the points of a network."""

import math
from typing import Any

from tools.vad_training.goal_curve import GoalCurve


class GoalPoints:
    """A network that is perfect in every goal has 5000 points, which the goals share."""

    TOTAL: float = 5000.0
    # What a perfect value of each goal brings. The share of right answers sums up the others and
    # counts half. Other goals than these count like one of the first three.
    STANDARD: dict[str, float] = {"own": 1430.0, "others": 1430.0, "noise": 1430.0, "right": 710.0}

    @staticmethod
    def s_Share(parts: list[tuple[Any, float, float]], curve: GoalCurve) -> Any:
        """Return the points of (value, goal, count) as a share of the most there can be.

        Only the ratio of the counts matters. When none counts, all count the same.
        """
        try:
            total = sum(count for *_, count in parts)
            counts = [count / total if total > 0.0 else 1.0 / len(parts) for *_, count in parts]
            return sum(count * curve.m_share(value, goal)
                       for (value, goal, _), count in zip(parts, counts, strict=True))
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
