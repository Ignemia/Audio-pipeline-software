"""One cell of a training program: what is trained, how, and for how long."""

from dataclasses import dataclass, field
from typing import Any

from tools.vad_training.enums import TrainingMethod
from tools.vad_training.step_goals import StepGoals


@dataclass(frozen=True)
class ProgramStep:
    """A step never changes; the designer replaces it by another one.

    With goals it trains again and again, always from the best network so far, until that one
    reaches them. Without goals it trains once. A round whose network reaches the goals ends then,
    or goes on for a least time or some generations more, in which it may become smaller and
    better, see GoalWatch.
    """

    m_method: TrainingMethod = TrainingMethod.HYBRID
    m_minutes: float = 20.0
    m_goals: StepGoals = field(default_factory=StepGoals)
    m_most: int = 0  # rounds after which it gives up on the goals, 0 = never
    m_fresh: bool = False  # does not start from the best network of its sound
    m_place: int = 1  # its turn in the stage; the same number: from left to right
    m_least: float = 0.0  # minutes that a round trains even when the goals are reached, 0: off
    m_more: int = 0  # generations that it trains after the goals are reached, 0: none
    m_both: bool = False  # with both it ends after both, not at the first of them

    MINUTES = (1.0, 1440.0)
    ROUNDS_MOST = 1000
    MORE_MOST = 100_000
    PLACES = 6

    def __post_init__(self) -> bool:
        """Refuse values that no step can have."""
        try:
            least, most = self.MINUTES
            if self.m_method != TrainingMethod.JOIN and not least <= self.m_minutes <= most:
                raise ValueError(f"Minutes: must be from {least:g} to {most:g}")
            if not 0 <= self.m_most <= self.ROUNDS_MOST:
                raise ValueError(f"Rounds: must be from 0 to {self.ROUNDS_MOST}")
            if not 0.0 <= self.m_least <= max(least, self.m_minutes):
                raise ValueError(f"Least time: must be from 0 to the {self.m_minutes:g} minutes "
                                 "of a round")
            if not 0 <= self.m_more <= self.MORE_MOST:
                raise ValueError(f"Generations: must be from 0 to {self.MORE_MOST}")
            if not 1 <= self.m_place <= self.PLACES:
                raise ValueError(f"Order: must be from 1 to {self.PLACES}")
            return True
        except ValueError:
            raise
        finally:
            pass

    def m_time(self) -> float:
        """Return the minutes it trains; only joining takes no time worth counting."""
        try:
            return 0.0 if self.m_method == TrainingMethod.JOIN else self.m_minutes
        except Exception:
            raise
        finally:
            pass

    def m_stays(self) -> bool:
        """Return whether a round goes on after its goals are reached."""
        try:
            return self.m_least > 0.0 or self.m_more > 0
        except Exception:
            raise
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return the values for a file."""
        try:
            return {"method": self.m_method.value, "minutes": self.m_minutes,
                    "goals": self.m_goals.m_to_dict(), "most": self.m_most,
                    "fresh": self.m_fresh, "place": self.m_place,
                    "least": self.m_least, "more": self.m_more, "both": self.m_both}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: dict[str, Any]) -> "ProgramStep":
        """Return the step of a file; raises ValueError for values it cannot have."""
        try:
            return ProgramStep(
                TrainingMethod(raw["method"]), float(raw["minutes"]),
                StepGoals.s_FromDict(raw.get("goals", {})), int(raw.get("most", 0)),
                bool(raw.get("fresh", False)), int(raw.get("place", 1)),
                float(raw.get("least", 0.0)), int(raw.get("more", 0)), bool(raw.get("both", False)),
            )
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"not a step: {exc}") from exc
        finally:
            pass
