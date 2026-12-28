"""How one kind of rating turns values into points."""

from dataclasses import dataclass, field
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.goal_rewards import GoalRewards


@dataclass(frozen=True)
class PointScheme:
    """How the goals share the points, the curve of a goal, goals of its own, and the rewards.

    Only the rating of the whole network has goals of its own: it is the same in every stage.
    The rating in a stage is held against the goals of that stage; trainings use that one.
    """

    m_split: dict[str, float] = field(default_factory=lambda: dict(GoalPoints.STANDARD))
    m_curve: GoalCurve = field(default_factory=GoalCurve)
    m_goals: dict[str, float] = field(
        default_factory=lambda: dict.fromkeys(GoalPoints.STANDARD, PointScheme.GOAL))
    m_rewards: GoalRewards = field(default_factory=GoalRewards)

    GOAL = 90.0  # percent, for everything

    def __post_init__(self) -> bool:
        """Refuse what cannot be used."""
        try:
            names = set(GoalPoints.STANDARD)
            if set(self.m_split) != names or min(self.m_split.values()) < 0.0:
                raise ValueError("every goal needs points, 0 or more")
            if set(self.m_goals) != names or not all(
                0.0 < goal <= GoalCurve.FULL for goal in self.m_goals.values()
            ):
                raise ValueError(f"goals must be above 0 and at most {GoalCurve.FULL:g} %")
            return True
        except ValueError:
            raise
        finally:
            pass

    def m_count(self, name: str) -> float:
        """Return what a perfect value of a goal brings; unknown ones count like the first."""
        try:
            return self.m_split.get(name, self.m_split[next(iter(GoalPoints.STANDARD))])
        except Exception:
            raise
        finally:
            pass

    def m_points(self, parts: list[tuple[float, float, float]]) -> float:
        """Return the points for (value, goal, count)."""
        try:
            return self.m_most() * float(GoalPoints.s_Share(parts, self.m_curve, self.m_rewards))
        except ValueError:
            raise
        finally:
            pass

    def m_most(self) -> float:
        """Return the points of a perfect network."""
        try:
            return GoalPoints.TOTAL + self.m_rewards.m_most()
        except Exception:
            raise
        finally:
            pass

    def m_met(self) -> float:
        """Return the points of a network that just reaches every goal."""
        try:
            return GoalPoints.TOTAL * self.m_curve.m_met() + self.m_rewards.m_most()
        except Exception:
            raise
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return the values for a file."""
        try:
            return {"split": dict(self.m_split), "curve": self.m_curve.m_to_list(),
                    "goals": dict(self.m_goals), "rewards": self.m_rewards.m_to_list()}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: Any) -> "PointScheme":
        """Return the scheme of a file; what is missing or damaged is standard."""
        try:
            standard = PointScheme()
            raw = raw if isinstance(raw, dict) else {}

            def Merged(name: str, known: dict[str, float]) -> dict[str, float]:
                """Return known values with the usable stored ones."""
                stored = raw.get(name)
                stored = stored if isinstance(stored, dict) else {}
                return {one: float(stored[one]) if isinstance(stored.get(one), int | float)
                        else value for one, value in known.items()}

            return PointScheme(Merged("split", standard.m_split),
                               GoalCurve.s_FromList(raw.get("curve")),
                               Merged("goals", standard.m_goals),
                               GoalRewards.s_FromList(raw.get("rewards")))
        except ValueError as exc:
            return AppLog.s_Expected(exc, PointScheme())
        finally:
            pass
