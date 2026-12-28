"""What the size of a network costs."""

from dataclasses import asdict, dataclass
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.training_rating import TrainingRating


@dataclass(frozen=True)
class SizeRule:
    """Neurons and connections each cost nothing up to the first number, then more and more up to
    their price at the limit, and beyond it a lot. Both costs add up, in percent of the points.
    """

    m_neurons_free: float
    m_neurons_most: float
    m_neurons_cost: float  # at the limit, percent of the points
    m_neurons_beyond: float  # percent of the points for every 10 % over the limit
    m_links_free: float
    m_links_most: float
    m_links_cost: float
    m_links_beyond: float

    FULL = 100.0
    PER = 10.0  # percent over the limit that the last numbers are for
    NAMES = {
        "neurons_free": "neurons_goldilocks_max", "neurons_most": "neurons_acceptable_max",
        "neurons_cost": "small_penalty", "neurons_beyond": "steep_penalty",
        "links_free": "links_goldilocks_max", "links_most": "links_acceptable_max",
        "links_cost": "links_small_penalty", "links_beyond": "links_steep_penalty",
    }
    LEAST = ("neurons_acceptable_min", "neurons_goldilocks_min", "links_acceptable_min",
             "links_goldilocks_min")

    def __post_init__(self) -> bool:
        """Refuse what the rating cannot use."""
        try:
            for name, value in self.m_to_dict().items():
                low, high = self.s_Limits(name)
                if not low <= value <= high:
                    raise ValueError(f"It must be from {low:g} to {high:g}.")
            if self.m_neurons_free > self.m_neurons_most or self.m_links_free > self.m_links_most:
                raise ValueError("What costs nothing cannot be more than the limit.")
            return True
        except ValueError:
            raise
        finally:
            pass

    @staticmethod
    def s_Scale(name: str) -> float:
        """Return by what the rating's own value is multiplied to be shown."""
        try:
            return {"cost": SizeRule.FULL, "beyond": SizeRule.PER}.get(name.partition("_")[2], 1.0)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Limits(name: str) -> tuple[float, float]:
        """Return the smallest and the largest value that can be set."""
        try:
            low, high = TrainingRating.LIMITS[SizeRule.NAMES[name]]
            scale = SizeRule.s_Scale(name)
            return low * scale, high * scale
        except KeyError as exc:
            raise ValueError(f"there is no number '{name}'") from exc
        finally:
            pass

    @staticmethod
    def s_Of(rule: TrainingRating) -> "SizeRule":
        """Return what a rule of the trainings says about the size."""
        try:
            values = rule.m_to_dict()
            return SizeRule(**{f"m_{name}": round(values[known] * SizeRule.s_Scale(name), 6)
                               for name, known in SizeRule.NAMES.items()})
        except Exception as exc:
            raise ValueError(f"no size in this rule: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: Any, standard: "SizeRule") -> "SizeRule":
        """Return stored numbers; the standard when they are missing or damaged."""
        try:
            known = standard.m_to_dict()
            return SizeRule(**{f"m_{name}": float(raw[name]) for name in known})
        except (KeyError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, standard)
        finally:
            pass

    def m_to_dict(self) -> dict[str, float]:
        """Return the numbers by name."""
        try:
            return {name.removeprefix("m_"): value for name, value in asdict(self).items()}
        except Exception:
            raise
        finally:
            pass

    def m_apply(self, rule: TrainingRating) -> TrainingRating:
        """Give a rule these sizes; a least size above what is free now goes down with it."""
        try:
            values = {known: self.m_to_dict()[name] / self.s_Scale(name)
                      for name, known in self.NAMES.items()}
            old = rule.m_to_dict()
            for name in self.LEAST:
                free = values[f"{name.partition('_')[0]}_goldilocks_max"]
                values[name] = min(old[name], free)
            rule.m_from_dict(values)
            return rule
        except Exception as exc:
            raise ValueError(f"the sizes cannot be used: {exc}") from exc
        finally:
            pass

    def m_cost(self, neurons: float | None, links: float | None) -> float:
        """Return what a size costs, in percent of the points, at most all of them."""
        try:
            rule = TrainingRating()
            rule.m_from_dict(dict.fromkeys(self.LEAST, 0.0))
            cut = self.m_apply(rule).m_size_cut(neurons, links)
            return self.FULL * min(1.0 - TrainingRating.LEAST_LEFT, cut)
        except Exception:
            raise
        finally:
            pass
