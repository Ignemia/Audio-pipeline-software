"""One cell of a training program: what is trained, how, and for how long."""

from dataclasses import dataclass
from typing import Any

from tools.vad_training.enums import TrainingMethod


@dataclass(frozen=True)
class ProgramStep:
    """A step never changes; the designer replaces it by another one."""

    m_method: TrainingMethod = TrainingMethod.HYBRID
    m_minutes: float = 20.0
    m_until: float = 0.0  # % right at which it ends early, 0 = never
    m_fresh: bool = False  # does not start from the best network of its sound
    m_place: int = 1  # its turn in the round; the same number: from left to right

    MINUTES = (1.0, 1440.0)
    UNTIL_MOST = 100.0
    PLACES = 6

    def __post_init__(self) -> bool:
        """Refuse values that no step can have."""
        try:
            least, most = self.MINUTES
            if self.m_method != TrainingMethod.JOIN and not least <= self.m_minutes <= most:
                raise ValueError(f"Minutes: must be from {least:g} to {most:g}")
            if not 0.0 <= self.m_until <= self.UNTIL_MOST:
                raise ValueError(f"Ends early: must be from 0 to {self.UNTIL_MOST:g} %")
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

    def m_to_dict(self) -> dict[str, Any]:
        """Return the values for a file."""
        try:
            return {"method": self.m_method.value, "minutes": self.m_minutes,
                    "until": self.m_until, "fresh": self.m_fresh, "place": self.m_place}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: dict[str, Any]) -> "ProgramStep":
        """Return the step of a file; raises ValueError for values it cannot have."""
        try:
            return ProgramStep(
                TrainingMethod(raw["method"]), float(raw["minutes"]), float(raw.get("until", 0.0)),
                bool(raw.get("fresh", False)), int(raw.get("place", 1)),
            )
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"not a step: {exc}") from exc
        finally:
            pass
