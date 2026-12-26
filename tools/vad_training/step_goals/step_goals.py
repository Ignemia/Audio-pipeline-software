"""What a network must reach before its stage is over."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.shown_schemes import ShownSchemes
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
    m_speech: float = 0.0  # of a combined network: each voice let through
    m_whisper: float = 0.0
    m_singing: float = 0.0
    m_kinds: float = 0.0  # of a combined network: the voice it tells worst from the others

    SPECIALIST = ("right", "own", "others", "noise")
    TOGETHER = ("rating", "right", "speech", "whisper", "singing", "noise", "kinds")
    # what the whole rating looks at: like which goal it is counted, and with which share
    ALONE = {name: (name, 1.0) for name in ("own", "others", "noise", "right")}
    COMBINED = {
        "speech": ("own", 1 / 3), "whisper": ("own", 1 / 3), "singing": ("own", 1 / 3),
        "kinds": ("others", 1.0), "noise": ("noise", 1.0), "right": ("right", 1.0),
    }
    NAMES = {
        "right": "right", "own": "own sound", "others": "refuses voices",
        "noise": "refuses noise", "rating": "rating", "size": "size", "speech": "speech",
        "whisper": "whisper", "singing": "singing", "kinds": "tells voices apart",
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
                "noise": ("right", "own", "others"), "joined": StepGoals.TOGETHER,
                "small": (StepGoals.LESS_IS_BETTER, *StepGoals.TOGETHER),
            }.get(column, StepGoals.SPECIALIST)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Values(
        facts: dict[str, Any], rating: float | None = None, size: float | None = None
    ) -> dict[str, float | None]:
        """Return what a measured network reaches, in percent, and its size; None: not measured.

        facts are those of Rating_Measure; rating and size (0 to 1) are only for whole networks.
        """
        try:
            def Share(value: float | None, turned: bool = False) -> float | None:
                """Return a share in percent, or what is missing to all."""
                if value is None:
                    return None
                return round(100.0 * (1.0 - float(value) if turned else float(value)), 2)

            told = [share for share in facts.get("kinds") or () if share is not None]
            return {
                "right": Share(TrainingRating.s_Opening(facts)) if facts else None,
                "own": Share(facts.get("open_speech")),
                "others": Share(facts.get("open_others"), True),
                "noise": Share(facts.get("open_noise"), True),
                "rating": Share(rating), "size": Share(size),
                **{name: Share(facts.get(f"open_{name}"))
                   for name in ("speech", "whisper", "singing")},
                "kinds": Share(min(told)) if told else None,
                "neurons": facts.get("neurons"), "links": facts.get("links"),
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

    def m_points(self, values: Mapping[str, float | None]) -> tuple[float, float] | None:
        """Return a network's points in this stage and those of a perfect one; None: no goals.

        The goals that are asked share the points. What was not measured has none. A network for
        one voice pays for its size, as in training.
        """
        try:
            scheme, parts = ShownSchemes.c_Stage, []
            for name, wanted in self.m_asked().items():
                value = values.get(name)
                if value is not None and name == self.LESS_IS_BETTER:
                    value = wanted * wanted / max(value, 1e-9)  # half the size is twice as good
                parts.append((value or 0.0, wanted, scheme.m_count(name)))
            if not parts:
                return None
            left = 1.0 - self.s_Cost(values) / self.MOST
            return scheme.m_points(parts) * left, GoalPoints.TOTAL
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Cost(values: Mapping[str, float | None]) -> float:
        """Return what the size of a network for one voice costs, in percent of its points."""
        try:
            if ShownSchemes.c_Size is None or values.get("others") is None:
                return 0.0
            return ShownSchemes.c_Size.m_cost(values.get("neurons"), values.get("links"))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Whole(values: Mapping[str, float | None]) -> float | None:
        """Return a network's points as a whole: the same rating in every stage and program.

        A combined network has no own sound and no other voices. There the three voices share the
        points of the first, and telling them apart has those of the second.
        """
        try:
            scheme, parts = ShownSchemes.c_Whole, []
            alone = values.get("others") is not None
            use = StepGoals.ALONE if alone else StepGoals.COMBINED
            for name, (like, share) in use.items():
                value = values.get(name)
                if value is not None:
                    parts.append((value, scheme.m_goals[like], share * scheme.m_split[like]))
            return scheme.m_points(parts) if parts else None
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
