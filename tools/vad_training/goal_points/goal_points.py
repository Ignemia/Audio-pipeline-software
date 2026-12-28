"""How the goals share the points of a network."""

import math
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.goal_rewards import GoalRewards


class GoalPoints:
    """A network that is perfect in every goal has 5000 points, which the goals share, and the
    whole reward for reaching all of them.
    """

    TOTAL: float = 5000.0
    # What a perfect value of each goal brings. The share of right answers sums up the others and
    # counts half. Other goals than these count like one of the first three.
    STANDARD: dict[str, float] = {"own": 1430.0, "others": 1430.0, "noise": 1430.0, "right": 710.0}

    @staticmethod
    def s_Share(
        parts: list[tuple[Any, float, float]], curve: GoalCurve,
        rewards: GoalRewards | None = None,
    ) -> Any:
        """Return the points of (value, goal, count) as a share of the most there can be.

        Only the ratio of the counts matters. When none counts, all count the same.
        """
        try:
            total = sum(count for *_, count in parts)
            counts = [count / total if total > 0.0 else 1.0 / len(parts) for *_, count in parts]
            share = sum(count * curve.m_share(value, goal)
                        for (value, goal, _), count in zip(parts, counts, strict=True))
            if rewards is None or not rewards.m_most():
                return share
            most = GoalPoints.TOTAL + rewards.m_most()
            return (GoalPoints.TOTAL * share + rewards.m_given(parts)) / most
        except Exception as exc:
            raise ValueError(f"no share of the points: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Words(points: float, most: float) -> str:
        """Return points as text; they are rounded down, so a missed goal never looks reached."""
        try:
            return f"{math.floor(points + 1e-6):,} / {most:,.0f}"
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, "")
        finally:
            pass
