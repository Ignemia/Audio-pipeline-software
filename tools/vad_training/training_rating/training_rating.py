"""What counts as a good network: the one rule every method is trained and compared by."""

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.goal_rewards import GoalRewards
from tools.vad_training.rating_limits import RatingLimits
from tools.vad_training.rule_extras import RuleExtras


class TrainingRating:
    """Rating = weighted geometric mean of opening, whispers, singing and the right kind.

    Opening is 1 less the opening error, whispers and singing are how well they are told from
    noise, the right kind how often speech, whisper and singing are called what they are. On this
    one scale 0.5 is worthless and 1 perfect. As a product, no part can hide a bad other one. A
    network that is always open tells nothing apart and earns nothing.

    Whispers and singing dropped as noise then cut the rating along a cubic curve: nothing up to
    the free share, everything at the most a network can survive. The size of an evolved network
    is judged by zones, for hidden neurons and for connections: nothing in the goldilocks zone, a
    small and gradually rising cut up to the edge of the acceptable zone, and a very steep one
    beyond it. Resonances only ever add: up to the bonus, for bands better than the fixed ones of
    an average voice. Accepted is a network by two tests: its opening error and the right kind.
    """

    FILE: str = "rating.json"
    FORMANTS: int = 5
    KINDS: tuple[str, ...] = ("speech", "whisper", "singing")  # in the order of VoiceKind
    # cut = LINEAR x way + (1 - LINEAR) x way^3; way: 0 at the free share, 1 at the survivable.
    # With 2 % and 50 % this LINEAR makes 10 % dropped cost 10 % of the rating.
    CUT_LINEAR: float = 0.589
    LEAST_SPAN: float = 0.05  # between those two shares
    LEAST_LEFT: float = 0.01  # of the rating, so that eliminated networks still have an order
    LEAST_FLOOR: float = 0.05  # with a single voice the average is perfect: keep the scale sane
    # placement and width that the average training voice reaches (measured on the dev scenes)
    AVERAGE_VOICE: dict[str, list[float]] = {
        "placement": [0.836, 0.892, 0.852, 0.699, 0.702],
        "width": [0.829, 0.901, 0.872, 0.878, 0.893],
    }
    LIMITS: dict[str, tuple[float, float]] = RatingLimits.VALUES

    # each measure has its own; stored before that, connections cost the same as neurons
    PENALTIES: dict[str, tuple[str, str]] = {
        "neurons": ("small_penalty", "steep_penalty"),
        "links": ("links_small_penalty", "links_steep_penalty"),
    }
    # the edges of each measure, from the smallest to the largest
    SIZE: tuple[str, ...] = ("neurons", "links", "wiring")  # facts that m_size_cut asks for
    ZONE_EDGES: tuple[str, ...] = (
        "acceptable_min", "goldilocks_min", "goldilocks_max", "acceptable_max",
    )

    def __init__(self) -> None:
        """Start with the standard rule."""
        try:
            self.m_speech_power: float = 4.0
            self.m_placement_share: float = 0.5
            self.m_opening_penalty: float = 0.1  # for a scene without speech that opens at all
            self.m_open_time_penalty: float = 6.0  # for the share of all noise let through
            self.m_whisper_power: float = 4.0  # for telling whispers from noise
            self.m_free_whisper: float = 0.02  # share of dropped whispers that costs nothing
            self.m_survive_whisper: float = 0.5
            self.m_singing_power: float = 2.0  # for telling singing from noise
            self.m_free_singing: float = 0.10
            self.m_survive_singing: float = 0.40
            self.m_kinds_power: float = 4.0  # for the right kind of voice
            self.m_resonance_bonus: float = 0.05  # most that good bands add
            self.m_neurons_acceptable_min: float = 8.0
            self.m_neurons_goldilocks_min: float = 12.0
            self.m_neurons_goldilocks_max: float = 32.0
            self.m_neurons_acceptable_max: float = 64.0
            self.m_links_acceptable_min: float = 24.0
            self.m_links_goldilocks_min: float = 32.0
            self.m_links_goldilocks_max: float = 256.0
            self.m_links_acceptable_max: float = 768.0
            self.m_small_penalty: float = 0.05
            self.m_steep_penalty: float = 2.0
            self.m_links_small_penalty: float = 0.05
            self.m_links_steep_penalty: float = 2.0
            self.m_formant_weights: list[float] = [1.0] * self.FORMANTS
            self.m_accept_error: float = 0.025
            self.m_accept_kinds: float = 0.80
            # only for a specialist: what recognising its sound and refusing other voices count;
            # the rest is for refusing noise. 0 is a network with all answers.
            self.m_own_share: float = 0.0
            self.m_others_share: float = 0.0
            # only for a specialist: the goals of its stage; 0 is not asked
            self.m_goal_right: float = 0.0  # by the shares above
            self.m_goal_own: float = 0.0
            self.m_goal_others: float = 0.0
            self.m_goal_noise: float = 0.0
            # only for a specialist: how its goals share the points
            self.m_points_right: float = GoalPoints.STANDARD["right"]
            self.m_points_own: float = GoalPoints.STANDARD["own"]
            self.m_points_others: float = GoalPoints.STANDARD["others"]
            self.m_points_noise: float = GoalPoints.STANDARD["noise"]
            self.m_points_curve: GoalCurve = GoalCurve()
            self.m_points_rewards: GoalRewards = GoalRewards()
            # only for a specialist: price of its neurons, size limits, and what comes first
            self.m_extras: RuleExtras = RuleExtras()
            # only for a GRU with all answers, see TeacherRating
            self.m_gru_noise_most: float = 0.4  # share of all noise; a louder GRU is never kept
            self.m_gru_noise_cost: float = 0.1  # of the score, for a GRU just below that
            self.m_gru_noise_error: float = 0.125  # of the training error; a voice counts 1
            self.m_floor: dict[str, Any] = self.AVERAGE_VOICE
        except Exception as exc:
            raise RuntimeError("Failed to initialize TrainingRating") from exc
        finally:
            pass

    @staticmethod
    def s_Load(folder: Path) -> "TrainingRating":
        """Return the rule stored in a folder; the standard one when there is none."""
        try:
            rating = TrainingRating()
            path = Path(folder) / TrainingRating.FILE
            if path.is_file():
                rating.m_from_dict(json.loads(path.read_text(encoding="utf-8")))
            return rating
        except (OSError, ValueError, TypeError) as exc:
            return AppLog.s_Expected(exc, TrainingRating())
        finally:
            pass

    def m_save(self, folder: Path) -> bool:
        """Store the rule in a folder."""
        try:
            Path(folder).mkdir(parents=True, exist_ok=True)
            text = json.dumps(self.m_to_dict(), indent=1)
            EvolutionRunFolder.s_Write(Path(folder) / self.FILE, text.encode("utf-8"))
            return True
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return every value by name."""
        try:
            values: dict[str, Any] = {name: getattr(self, f"m_{name}") for name in self.LIMITS}
            values["formant_weights"] = list(self.m_formant_weights)
            values["points_curve"] = self.m_points_curve.m_to_list()
            values["points_rewards"] = self.m_points_rewards.m_to_list()
            values["extras"] = self.m_extras.m_to_dict()
            return values
        except Exception as exc:
            return AppLog.s_Handled(exc, {})
        finally:
            pass

    def m_from_dict(self, raw: dict[str, Any]) -> bool:
        """Take over values; each is kept within its limits, unknown names are ignored.

        The four edges of a size measure are put in order when they were entered otherwise.
        """
        try:
            for old, new in zip(*self.PENALTIES.values(), strict=True):
                if old in raw and new not in raw:
                    raw = {**raw, new: raw[old]}
            for name, (low, high) in self.LIMITS.items():
                if name in raw:
                    setattr(self, f"m_{name}", min(high, max(low, float(raw[name]))))
            for measure in ("neurons", "links"):
                names = [f"m_{measure}_{edge}" for edge in self.ZONE_EDGES]
                ordered = sorted(getattr(self, name) for name in names)
                for name, value in zip(names, ordered, strict=True):
                    setattr(self, name, value)
            weights = [min(2.0, max(0.0, float(w))) for w in raw.get("formant_weights", [])]
            if len(weights) == self.FORMANTS and sum(weights) > 0.0:
                self.m_formant_weights = weights
            if "points_curve" in raw:
                self.m_points_curve = GoalCurve.s_FromList(raw["points_curve"])
            if "points_rewards" in raw:
                self.m_points_rewards = GoalRewards.s_FromList(raw["points_rewards"])
            if "extras" in raw:
                self.m_extras = RuleExtras.s_FromDict(raw["extras"])
            return True
        except (TypeError, ValueError):
            raise
        finally:
            pass

    def m_band_error(self, facts: dict[str, Any]) -> float:
        """Return the weighted band error: 0 is perfect."""
        try:
            weights, share = np.array(self.m_formant_weights), self.m_placement_share
            parts = [np.log(np.maximum(1e-6, facts[name])) for name in ("placement", "width")]
            each = -(share * parts[0] + (1.0 - share) * parts[1])
            return float((weights * each).sum() / weights.sum())
        except Exception as exc:
            raise ValueError(f"bands were not measured: {exc}") from exc
        finally:
            pass

    def m_floor_error(self) -> float:
        """Return the band error of the average voice under this rule."""
        try:
            return max(self.LEAST_FLOOR, self.m_band_error(self.m_floor))
        except ValueError as exc:
            return AppLog.s_Expected(
                exc, max(self.LEAST_FLOOR, self.m_band_error(self.AVERAGE_VOICE)))
        finally:
            pass

    def m_resonance(self, facts: dict[str, Any]) -> float:
        """Return the resonance score: 0.5 like an average voice, 1 perfect."""
        try:
            floor = facts.get("floor") or self.AVERAGE_VOICE
            scale = max(self.LEAST_FLOOR, self.m_band_error(floor))
            return float(0.5 ** (self.m_band_error(facts) / scale))
        except ValueError as exc:
            return AppLog.s_Expected(exc, 0.0)
        finally:
            pass

    def m_bonus(self, facts: dict[str, Any]) -> float:
        """Return what the rating is multiplied by for its resonances: never less than 1."""
        try:
            better = 2.0 * (self.m_resonance(facts) - 0.5)
            return 1.0 + self.m_resonance_bonus * min(1.0, max(0.0, better))
        except Exception as exc:
            return AppLog.s_Handled(exc, 1.0)
        finally:
            pass

    def m_whisper_cut(self, dropped: Any) -> Any:
        """Return the share of the rating lost for a share of dropped whispers."""
        try:
            return self.__m_cut(dropped, self.m_free_whisper, self.m_survive_whisper)
        except Exception:
            raise
        finally:
            pass

    def m_singing_cut(self, dropped: Any) -> Any:
        """Return the share of the rating lost for a share of dropped singing."""
        try:
            return self.__m_cut(dropped, self.m_free_singing, self.m_survive_singing)
        except Exception:
            raise
        finally:
            pass

    def __m_cut(self, dropped: Any, free: float, most: float) -> Any:
        """Return the cut for a dropped share (number or tensor).

        Past the survivable share it keeps rising in a straight line, so training always has a
        direction to improve in.
        """
        try:
            way = (dropped - free) / max(self.LEAST_SPAN, most - free)
            way = way * (way > 0.0)
            over = (way - 1.0) * (way > 1.0)
            inside, cubic = way - over, 1.0 - self.CUT_LINEAR
            curve = self.CUT_LINEAR * inside + cubic * inside**3
            return curve + (self.CUT_LINEAR + 3.0 * cubic) * over
        except Exception as exc:
            raise ValueError(f"dropped voices cannot be weighed: {exc}") from exc
        finally:
            pass

    def m_size_cut(
        self, neurons: float | None, links: float | None, wiring: list[int] | None = None
    ) -> float:
        """Return the share of the rating lost for the size: hidden neurons and connections, and
        for the price of the neurons, whose wiring is that of NeuronPrice.

        None (a GRU, whose size is a setting and not evolved) costs nothing. Each measure costs
        nothing in its goldilocks zone, rises in a straight line to the small penalty at the edge
        of the acceptable zone, and past that edge adds the steep penalty times the distance as a
        share of the edge. It is not capped: a size further out always costs more.
        """
        try:
            cut = self.m_extras.m_cut(self.__m_sizes(
                {"neurons": neurons, "links": links, "wiring": wiring}))
            for measure, count in (("neurons", neurons), ("links", links)):
                if count is None:
                    continue
                least, ideal_least, ideal_most, most = (
                    getattr(self, f"m_{measure}_{edge}") for edge in self.ZONE_EDGES
                )
                small, steep = (getattr(self, f"m_{name}") for name in self.PENALTIES[measure])
                for distance, width, past, edge in (
                    (ideal_least - count, ideal_least - least, least - count, least),
                    (count - ideal_most, most - ideal_most, count - most, most),
                ):
                    if width > 0.0:  # no acceptable zone on this side: only the steep part
                        cut += small * min(1.0, max(0.0, distance) / width)
                    cut += steep * max(0.0, past) / max(1.0, edge)
            return cut
        except Exception as exc:
            raise ValueError(f"size cannot be weighed: {exc}") from exc
        finally:
            pass

    def m_kind_parts(self, facts: dict[str, Any]) -> list[tuple[float | None, float]]:
        """Return each kind's share of right answers with its part of the importance."""
        try:
            shares = facts.get("kinds") or []
            return [(share, self.m_kinds_power / len(self.KINDS)) for share in shares]
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    @staticmethod
    def s_Opening(facts: dict[str, Any]) -> float:
        """Return how well a measured network opens for voices only: 1 less its opening error."""
        try:
            return round(1.0 - float(facts["opening_error"]), 4)
        except (KeyError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, 0.0)
        finally:
            pass

    @staticmethod
    def s_Mean(parts: list[tuple[float | None, float]]) -> float:
        """Return the geometric mean of (value, importance); None was not tested and is left out."""
        try:
            known = [(max(0.0, value), power) for value, power in parts if value is not None]
            total = sum(power for _, power in known)
            product = math.prod(value**power for value, power in known)
            return product ** (1.0 / total) if total > 0.0 else 0.0
        except Exception as exc:
            raise ValueError(f"no mean: {exc}") from exc
        finally:
            pass

    def m_rate(self, facts: dict[str, Any]) -> float:
        """Return the overall rating, 0 to 1: with goals the points for them."""
        try:
            if self.m_has_goals():
                cut = self.m_size_cut(*map(facts.get, self.SIZE))
                passed = [facts[f"open_{name}"] for name in ("speech", "others", "noise")]
                return float(self.m_goal_share(*passed)) * max(self.LEAST_LEFT, 1.0 - cut)
            rating = self.s_Mean([
                (1.0 - facts["opening_error"], self.m_speech_power),
                (facts.get("whisper_apart"), self.m_whisper_power),
                (facts.get("singing_apart"), self.m_singing_power),
                *self.m_kind_parts(facts),
            ])
            left = max(0.0, 1.0 - self.m_whisper_cut(facts.get("whisper") or 0.0))
            left *= max(0.0, 1.0 - self.m_singing_cut(facts.get("singing") or 0.0))
            left *= max(0.0, 1.0 - self.m_size_cut(*map(facts.get, self.SIZE)))
            return min(1.0, float(rating * max(self.LEAST_LEFT, left) * self.m_bonus(facts)))
        except KeyError:
            return 0.0
        finally:
            pass

    def __m_sizes(self, facts: dict[str, Any]) -> dict[str, float | None]:
        """Return neurons, links and price of a network; what is not known is None."""
        try:
            price = self.m_extras.m_price
            return {"neurons": facts.get("neurons"), "links": facts.get("links"),
                    "price": None if price is None else price.m_price(facts.get("wiring"))}
        except Exception:
            raise
        finally:
            pass

    def m_worth(self, facts: dict[str, Any]) -> float:
        """Return what decides which network is the best: the rating, and 1 more for a specialist
        that reaches every goal and keeps every limit, so it comes before all others.
        """
        try:
            accepted = self.m_has_goals() and self.m_extras.m_accepts(
                facts, self.s_Opening(facts), self.__m_sizes(facts),
                {name: getattr(self, f"m_goal_{name}") for name in GoalPoints.STANDARD})
            return self.m_rate(facts) + float(accepted)
        except Exception:
            raise
        finally:
            pass

    def m_is_specialist(self) -> bool:
        """True for the rule of a network that only recognises one sound."""
        try:
            return self.m_own_share > 0.0
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_has_goals(self) -> bool:
        """True when a specialist is judged by its goals: to find its sound and to refuse others.

        With only one of these always open, or always closed, would be perfect.
        """
        try:
            return self.m_is_specialist() and self.m_goal_own > 0.0 and (
                self.m_goal_others > 0.0 or self.m_goal_noise > 0.0)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_goal_share(self, own: Any, others: Any, noise: Any) -> Any:
        """Return the points as a share of the most there can be, for one network or an array.

        The values are what the gate lets through, 0 to 1. None was not tested and is left out.
        """
        try:
            refused = [None if share is None else 1.0 - share for share in (others, noise)]
            right = self.m_right(own, *refused)
            share = GoalPoints.s_Share([
                (100.0 * share, 100.0 * goal, count) for share, goal, count in (
                    (own, self.m_goal_own, self.m_points_own),
                    (refused[0], self.m_goal_others, self.m_points_others),
                    (refused[1], self.m_goal_noise, self.m_points_noise),
                    (right, self.m_goal_right, self.m_points_right),
                ) if goal > 0.0 and share is not None
            ], self.m_points_curve, self.m_points_rewards)
            return self.m_extras.m_share(
                share, {"own": own, "others": refused[0], "noise": refused[1], "right": right})
        except Exception as exc:
            raise ValueError(f"no points for the goals: {exc}") from exc
        finally:
            pass

    def m_shares(self) -> tuple[float, float, float]:
        """Return what own sound, other voices and noise count in a specialist's training error.

        Noise that a goal asks to refuse counts at least as much as other voices, or nothing
        would teach the network to refuse it.
        """
        try:
            own, others = self.m_own_share, self.m_others_share
            noise = max(0.0, 1.0 - own - others)
            if self.m_has_goals() and self.m_goal_noise > 0.0:
                noise = max(noise, others)
            total = own + others + noise
            return own / total, others / total, noise / total
        except Exception as exc:
            raise ValueError(f"nothing counts: {exc}") from exc
        finally:
            pass

    def m_right(self, own: Any, others: Any, noise: Any) -> Any:
        """Return a specialist's share of right answers from its three, for one or an array.

        None was not tested.
        """
        try:
            left = max(0.0, 1.0 - self.m_own_share - self.m_others_share)
            parts = [(own, self.m_own_share), (others, self.m_others_share), (noise, left)]
            known = [(share, count) for share, count in parts if share is not None]
            total = sum(count for _, count in known)
            return sum(share * count for share, count in known) / total if total > 0.0 else 0.0
        except Exception as exc:
            raise ValueError(f"no share of right answers: {exc}") from exc
        finally:
            pass

    def m_quality(self, facts: dict[str, Any]) -> float:
        """Return the rating a network would have if its size cost nothing."""
        try:
            return self.m_rate({**facts, "neurons": None, "links": None, "wiring": None})
        except Exception as exc:
            return AppLog.s_Handled(exc, 0.0)
        finally:
            pass

    def m_problems(self, facts: dict[str, Any]) -> list[str]:
        """Return what keeps a measured network from being accepted; empty when it passes.

        Only these two tests count, whatever else the network does badly.
        """
        try:
            error, problems = float(facts["opening_error"]), []
            if error >= self.m_accept_error:
                problems.append(
                    f"opening error {100 * error:.1f} %, must be below "
                    f"{100 * self.m_accept_error:.1f} %"
                )
            for name, share in zip(self.KINDS, facts["kinds"], strict=True):
                if share is not None and share < self.m_accept_kinds:
                    problems.append(
                        f"{name} recognised {share:.0%}, must be {self.m_accept_kinds:.0%}"
                    )
            return problems
        except Exception as exc:
            return AppLog.s_Handled(exc, ["not measured"])
        finally:
            pass
