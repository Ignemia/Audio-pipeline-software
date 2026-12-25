"""What a network must reach before its stage is over."""

from dataclasses import asdict, dataclass
from typing import Any

from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.training_rating import TrainingRating


@dataclass(frozen=True)
class StepGoals:
    """All in percent; 0 is not asked. Every one that is asked must be reached."""

    m_right: float = 0.0  # by the weights of the sound: own sound, other voices, noise
    m_own: float = 0.0
    m_others: float = 0.0
    m_noise: float = 0.0
    m_rating: float = 0.0  # of the whole network
    m_size: float = 0.0  # at most, of the joined network

    SPECIALIST = ("right", "own", "others", "noise")
    NAMES = {
        "right": "right", "own": "own sound", "others": "refuses voices",
        "noise": "refuses noise", "rating": "rating", "size": "size",
    }
    LESS_IS_BETTER = "size"
    MOST = 100.0

    def __post_init__(self) -> bool:
        """Refuse what cannot be reached."""
        try:
            for name, wanted in self.m_asked().items():
                if not 0.0 < wanted <= self.MOST:
                    raise ValueError(f"{self.NAMES[name]}: must be from 0 to {self.MOST:g} %")
            return True
        except ValueError:
            raise
        finally:
            pass

    @staticmethod
    def s_Names(column: str) -> tuple[str, ...]:
        """Return what can be asked of a column's network."""
        try:
            return {
                "noise": ("right", "own", "others"), "joined": ("rating",),
                "small": ("size", "rating"),
            }.get(column, StepGoals.SPECIALIST)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Values(
        facts: dict[str, Any], rating: float | None = None, size: float | None = None
    ) -> dict[str, float | None]:
        """Return what a measured network reaches, in percent; None was not measured.

        facts are those of Rating_Measure; rating and size (0 to 1) are only for whole networks.
        """
        try:
            def Share(value: float | None, turned: bool = False) -> float | None:
                """Return a share in percent, or what is missing to all."""
                if value is None:
                    return None
                return round(100.0 * (1.0 - float(value) if turned else float(value)), 2)

            return {
                "right": Share(TrainingRating.s_Opening(facts)) if facts else None,
                "own": Share(facts.get("open_speech")),
                "others": Share(facts.get("open_others"), True),
                "noise": Share(facts.get("open_noise"), True),
                "rating": Share(rating), "size": Share(size),
            }
        except (TypeError, ValueError) as exc:
            raise ValueError(f"no values: {exc}") from exc
        finally:
            pass

    def m_asked(self) -> dict[str, float]:
        """Return the goals that count."""
        try:
            return {name.removeprefix("m_"): value for name, value in asdict(self).items()
                    if value}
        except Exception:
            raise
        finally:
            pass

    def m_missing(self, values: dict[str, float | None]) -> dict[str, float]:
        """Return how many points every goal that is not reached is away."""
        try:
            away = {}
            for name, wanted in self.m_asked().items():
                value = values.get(name)
                if value is None:
                    away[name] = self.MOST
                else:
                    points = value - wanted if name == self.LESS_IS_BETTER else wanted - value
                    if points > 0.0:
                        away[name] = points
            return away
        except Exception:
            raise
        finally:
            pass

    def m_points(self, values: dict[str, float | None]) -> tuple[float, float] | None:
        """Return a network's points and those for reaching every goal; None: none are asked.

        The share of right answers only counts when nothing else is asked: it is the sum of the
        others. What was not measured has no points.
        """
        try:
            asked = self.m_asked()
            if len(asked) > 1:
                asked.pop("right", None)
            points = 0.0
            for name, wanted in asked.items():
                value = values.get(name)
                if value is not None and name == self.LESS_IS_BETTER:
                    value = wanted * wanted / max(value, 1e-9)  # half the size is twice as good
                points += 0.0 if value is None else float(GoalPoints.s_Points(value, wanted))
            return (points, GoalPoints.REACHED * len(asked)) if asked else None
        except Exception:
            raise
        finally:
            pass

    def m_is_met(self, values: dict[str, float | None]) -> bool:
        """True when something is asked and all of it is reached."""
        try:
            return bool(self.m_asked()) and not self.m_missing(values)
        except Exception:
            raise
        finally:
            pass

    def m_words(self, values: dict[str, float | None]) -> str:
        """Return the goal that is farthest away in words, else the first one."""
        try:
            asked, away = self.m_asked(), self.m_missing(values)
            if not asked:
                return ""
            name = max(away, key=lambda key: away[key]) if away else next(iter(asked))
            value, less = values.get(name), "at most " if name == self.LESS_IS_BETTER else ""
            if value is None:
                return f"until {self.NAMES[name]} {less}{asked[name]:g} %"
            return f"{self.NAMES[name]} {value:.0f} of {less}{asked[name]:g} %"
        except Exception:
            raise
        finally:
            pass

    def m_to_dict(self) -> dict[str, float]:
        """Return the values for a file."""
        try:
            return self.m_asked()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: dict[str, Any]) -> "StepGoals":
        """Return the goals of a file; raises ValueError for unknown ones."""
        try:
            return StepGoals(**{f"m_{name}": float(value) for name, value in raw.items()})
        except (TypeError, AttributeError) as exc:
            raise ValueError(f"no goals: {exc}") from exc
        finally:
            pass
