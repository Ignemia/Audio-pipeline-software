"""A rule by which no network may lose a goal to become smaller."""

from typing import Any

from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_rating import TrainingRating


class GoalKeeper(TrainingRating):
    """Rates like the rule it is made from, but a missed goal costs nearly everything.

    Among networks that reach all goals the points decide, which the size makes less. So the best
    one has the most points and is as near to the size limit as the goals allow.
    """

    LEFT: float = 0.001  # of the points, when a goal is missed: less than any size costs

    def __init__(self, rule: TrainingRating, goals: StepGoals) -> None:
        """Take over a rule; goals are those of the stage."""
        try:
            super().__init__()
            self.m_from_dict(rule.m_to_dict())
            self.m_goals: StepGoals = goals
        except Exception as exc:
            raise RuntimeError("Failed to initialize GoalKeeper") from exc
        finally:
            pass

    def m_rate(self, facts: dict[str, Any]) -> float:
        """Return the rating, 0 to 1; next to nothing when a goal is missed."""
        try:
            rating = super().m_rate(facts)
            missing = self.m_goals.m_missing(StepGoals.s_Values(facts))
            return rating * self.LEFT if missing else rating
        except (KeyError, TypeError, ValueError):
            return 0.0
        finally:
            pass
