"""What a rating looks at besides goals and size: price, limits, and one metric before others."""

from dataclasses import dataclass, field
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.point_scheme import PointScheme


@dataclass(frozen=True)
class RuleExtras:
    """Part of the rule of a network for one voice; made from the step it trains in."""

    m_price: NeuronPrice | None = None
    m_limits: dict[str, float] = field(default_factory=dict)  # neurons, links, price: at most
    m_priority: str = ""  # one of METRICS; empty: none
    m_lower: bool = False  # the metric is to become lower, else higher
    m_weight: float = 0.0  # what it counts beside all points, which count 1
    m_whole: PointScheme | None = None  # for SCORE: the points of the whole network

    SIZES = ("neurons", "links", "price")
    SCORE = "score"
    SHARES = ("right", "own", "others", "noise", SCORE)
    METRICS = (*SHARES, *SIZES)
    OVER = 0.1  # share of the points that is lost as soon as a limit is passed
    HALF = {"neurons": 16.0, "links": 192.0, "price": 10.0}  # a size that has half of the gain

    def m_over(self, sizes: dict[str, float | None]) -> list[str]:
        """Return the names of the limits that a network does not keep; unknown is not kept."""
        try:
            return [name for name, most in self.m_limits.items()
                    if (value := sizes.get(name)) is None or value > most]
        except Exception:
            raise
        finally:
            pass

    def m_accepts(
        self, facts: dict[str, Any], right: float, sizes: dict[str, float | None],
        goals: dict[str, float],
    ) -> bool:
        """Return whether a measured network reaches the goals, 0 to 1, and keeps the limits."""
        try:
            others, noise = (None if share is None else 1.0 - share for share in (
                facts.get("open_others"), facts.get("open_noise")))
            values = {"own": facts.get("open_speech"), "others": others, "noise": noise,
                      "right": right}
            for name, goal in goals.items():
                value = values[name]
                if goal > 0.0 and (value is None or round(value - goal, 4) < 0.0):
                    return False
            return not self.m_over(sizes)
        except Exception as exc:
            raise ValueError(f"it cannot be told whether it is accepted: {exc}") from exc
        finally:
            pass

    def m_cut(self, sizes: dict[str, float | None]) -> float:
        """Return the share of the points lost for neurons, links and price; None costs nothing.

        Beyond a limit more is lost the farther a network is away, so training finds back.
        """
        try:
            cut = 0.0
            if self.m_price is not None:
                cut += self.m_price.m_cut(sizes.get("price"))
            for name, most in self.m_limits.items():
                value = sizes.get(name)
                if value is not None and value > most:
                    cut += self.OVER + (value - most) / max(1.0, most)
            value = sizes.get(self.m_priority)
            if value is not None:
                small = self.HALF[self.m_priority] / (self.HALF[self.m_priority] + max(0.0, value))
                cut += self.m_weight * (1.0 - small if self.m_lower else small)
            return cut
        except Exception as exc:
            raise ValueError(f"the size cannot be weighed: {exc}") from exc
        finally:
            pass

    def m_share(self, share: Any, values: dict[str, Any]) -> Any:
        """Return a share of the points with the metric that comes first, for one or an array.

        values are own, others, noise and right, 0 to 1, more is better; None was not tested. All
        points and the best metric together are 1 again.
        """
        try:
            if self.m_priority not in self.SHARES or self.m_weight <= 0.0:
                return share
            value = self.__m_score(values) if self.m_priority == self.SCORE else (
                values.get(self.m_priority))
            if value is None:
                return share
            gain = 1.0 - value if self.m_lower else value
            return (share + self.m_weight * gain) / (1.0 + self.m_weight)
        except Exception as exc:
            raise ValueError(f"the metric cannot be weighed: {exc}") from exc
        finally:
            pass

    def __m_score(self, values: dict[str, Any]) -> Any:
        """Return the points of the whole network as a share of the most there can be."""
        try:
            scheme = self.m_whole or PointScheme()
            parts = [(GoalCurve.FULL * values[name], scheme.m_goals[name], count)
                     for name, count in scheme.m_split.items() if values.get(name) is not None]
            return GoalPoints.s_Share(parts, scheme.m_curve, scheme.m_rewards) if parts else None
        except Exception:
            raise
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return the values for a file."""
        try:
            return {
                "price": None if self.m_price is None else self.m_price.m_to_dict(),
                "limits": dict(self.m_limits), "priority": self.m_priority,
                "lower": self.m_lower, "weight": self.m_weight,
                "whole": None if self.m_whole is None else self.m_whole.m_to_dict(),
            }
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: Any) -> "RuleExtras":
        """Return the extras of a file; none when there are none or they are damaged."""
        try:
            price, whole = raw.get("price"), raw.get("whole")
            priority = str(raw.get("priority", ""))
            return RuleExtras(
                None if price is None else NeuronPrice.s_FromDict(price),
                {name: float(most) for name, most in raw.get("limits", {}).items()
                 if name in RuleExtras.SIZES},
                priority if priority in RuleExtras.METRICS else "", bool(raw.get("lower", False)),
                float(raw.get("weight", 0.0)),
                None if whole is None else PointScheme.s_FromDict(whole))
        except (AttributeError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, RuleExtras())
        finally:
            pass
