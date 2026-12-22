"""What counts as a good network: the one rule every method is trained and compared by."""

import json
from pathlib import Path
from typing import Any

import numpy as np


class TrainingRating:
    """Rating = (speech ^ power x resonance) ^ (1 / (power + 1)).

    Both parts use one scale: 0.5 is worthless (speech: guessing; resonance: the fixed bands of an
    average voice), 1 is perfect. As a product, neither part can hide a bad other one. Whispers
    dropped as noise then cut the rating along a cubic curve: nothing up to the accepted share,
    everything at the most a network can survive. Evolved networks outside the wanted size lose a
    little when they are too small, and with the square of the excess when they are too large.
    """

    FILE: str = "rating.json"
    FORMANTS: int = 5
    # cut = LINEAR x way + (1 - LINEAR) x way^3; way: 0 at the accepted share, 1 at the survivable.
    # With 2 % and 50 % this LINEAR makes 10 % dropped cost 10 % of the rating.
    WHISPER_LINEAR: float = 0.589
    LEAST_SPAN: float = 0.05  # between those two shares
    LEAST_LEFT: float = 0.01  # of the rating, so that eliminated networks still have an order
    LEAST_FLOOR: float = 0.05  # with a single voice the average is perfect: keep the scale sane
    # placement and width that the average training voice reaches (measured on the dev scenes)
    AVERAGE_VOICE: dict[str, list[float]] = {
        "placement": [0.836, 0.892, 0.852, 0.699, 0.702],
        "width": [0.829, 0.901, 0.872, 0.878, 0.893],
    }
    LIMITS: dict[str, tuple[float, float]] = {
        "speech_power": (1.0, 10.0),
        "placement_share": (0.0, 1.0),
        "opening_penalty": (0.0, 1.0),
        "survive_whisper": (0.1, 1.0),
        "neurons_low": (0.0, 50.0),
        "neurons_high": (10.0, 200.0),
        "links_low": (0.0, 500.0),
        "links_high": (100.0, 8000.0),
        "small_penalty": (0.0, 0.5),
        "large_penalty": (0.0, 2.0),
        "accept_speech": (0.5, 1.0),
        "accept_noise": (0.0, 1.0),
        "accept_whisper": (0.0, 1.0),
        "accept_resonance": (0.0, 1.0),
    }

    def __init__(self) -> None:
        """Start with the standard rule."""
        try:
            self.m_speech_power: float = 4.0
            self.m_placement_share: float = 0.5
            self.m_opening_penalty: float = 0.1
            self.m_survive_whisper: float = 0.5
            self.m_neurons_low: float = 8.0
            self.m_neurons_high: float = 50.0
            self.m_links_low: float = 50.0
            self.m_links_high: float = 2000.0
            self.m_small_penalty: float = 0.05
            self.m_large_penalty: float = 0.5
            self.m_formant_weights: list[float] = [1.0] * self.FORMANTS
            self.m_accept_speech: float = 0.90
            self.m_accept_noise: float = 0.25
            self.m_accept_whisper: float = 0.02
            self.m_accept_resonance: float = 0.55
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
        except (OSError, ValueError, TypeError):
            return TrainingRating()
        finally:
            pass

    def m_save(self, folder: Path) -> bool:
        """Store the rule in a folder."""
        try:
            Path(folder).mkdir(parents=True, exist_ok=True)
            text = json.dumps(self.m_to_dict(), indent=1)
            (Path(folder) / self.FILE).write_text(text, encoding="utf-8")
            return True
        except OSError:
            return False
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return every value by name."""
        try:
            values: dict[str, Any] = {name: getattr(self, f"m_{name}") for name in self.LIMITS}
            values["formant_weights"] = list(self.m_formant_weights)
            return values
        except Exception:
            return {}
        finally:
            pass

    def m_from_dict(self, raw: dict[str, Any]) -> bool:
        """Take over values; each is kept within its limits, unknown names are ignored."""
        try:
            for name, (low, high) in self.LIMITS.items():
                if name in raw:
                    setattr(self, f"m_{name}", min(high, max(low, float(raw[name]))))
            weights = [min(2.0, max(0.0, float(w))) for w in raw.get("formant_weights", [])]
            if len(weights) == self.FORMANTS and sum(weights) > 0.0:
                self.m_formant_weights = weights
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
        except ValueError:
            return max(self.LEAST_FLOOR, self.m_band_error(self.AVERAGE_VOICE))
        finally:
            pass

    def m_resonance(self, facts: dict[str, Any]) -> float:
        """Return the resonance score: 0.5 like an average voice, 1 perfect."""
        try:
            floor = facts.get("floor") or self.AVERAGE_VOICE
            scale = max(self.LEAST_FLOOR, self.m_band_error(floor))
            return float(0.5 ** (self.m_band_error(facts) / scale))
        except ValueError:
            return 0.0
        finally:
            pass

    def m_whisper_cut(self, dropped: Any) -> Any:
        """Return the share of the rating lost for a share of dropped whispers (number or tensor).

        Past the survivable share it keeps rising in a straight line, so training always has a
        direction to improve in.
        """
        try:
            span = max(self.LEAST_SPAN, self.m_survive_whisper - self.m_accept_whisper)
            way = (dropped - self.m_accept_whisper) / span
            way = way * (way > 0.0)
            over = (way - 1.0) * (way > 1.0)
            inside, cubic = way - over, 1.0 - self.WHISPER_LINEAR
            curve = self.WHISPER_LINEAR * inside + cubic * inside**3
            return curve + (self.WHISPER_LINEAR + 3.0 * cubic) * over
        except Exception as exc:
            raise ValueError(f"whispers cannot be weighed: {exc}") from exc
        finally:
            pass

    def m_size_cut(self, neurons: float | None, links: float | None) -> float:
        """Return the share of the rating lost for the size: hidden neurons and connections.

        None (a GRU, whose size is a setting and not evolved) costs nothing. Too few cost up to
        the small penalty; twice the most wanted costs the large one, three times four times that.
        """
        try:
            cut = 0.0
            for count, low, high in (
                (neurons, self.m_neurons_low, self.m_neurons_high),
                (links, self.m_links_low, self.m_links_high),
            ):
                if count is None:
                    continue
                cut += self.m_small_penalty * max(0.0, low - count) / max(1.0, low)
                cut += self.m_large_penalty * (max(0.0, count - high) / high) ** 2
            return cut
        except Exception as exc:
            raise ValueError(f"size cannot be weighed: {exc}") from exc
        finally:
            pass

    def m_rate(self, facts: dict[str, Any]) -> float:
        """Return the overall rating, 0 to 1."""
        try:
            power = self.m_speech_power
            speech = max(0.0, facts["speech"])
            rating = (speech**power * self.m_resonance(facts)) ** (1.0 / (power + 1.0))
            cut = self.m_whisper_cut(facts.get("whisper") or 0.0)
            size = self.m_size_cut(facts.get("neurons"), facts.get("links"))
            left = max(0.0, 1.0 - cut) * max(0.0, 1.0 - size)
            return float(rating * max(self.LEAST_LEFT, left))
        except KeyError:
            return 0.0
        finally:
            pass

    def m_problems(self, facts: dict[str, Any]) -> list[str]:
        """Return what keeps a measured network from being accepted; empty when it passes."""
        try:
            resonance = self.m_resonance(facts)
            problems = []
            if facts["speech"] < self.m_accept_speech:
                problems.append(
                    f"speech {100 * facts['speech']:.1f} < {100 * self.m_accept_speech:.0f}"
                )
            if facts["noise"] > self.m_accept_noise:
                problems.append(f"noise {facts['noise']:.0%} > {self.m_accept_noise:.0%}")
            if "whisper" not in facts:
                problems.append("whispers not measured")
            elif (facts["whisper"] or 0.0) > self.m_accept_whisper:  # None: no whispers to test
                problems.append(
                    f"whispers dropped {facts['whisper']:.0%} > {self.m_accept_whisper:.0%}"
                )
            if resonance < self.m_accept_resonance:
                problems.append(
                    f"resonance {100 * resonance:.1f} < {100 * self.m_accept_resonance:.0f}"
                )
            return problems
        except Exception:
            return ["not measured"]
        finally:
            pass
