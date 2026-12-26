"""The rating of a network that answers one question."""

from src.dsp_core import VoiceKind
from tools.vad_training.point_scheme import PointScheme
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.specialist_readout import SpecialistReadout
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_rating import TrainingRating


class SpecialistRule:
    """Only telling its sound from everything else counts, and the size.

    A quarter of the size that the user's rule allows, less what the joining adds. So four
    specialists within their limits make one network within the user's.

    Noise let through costs a voice little, because the noise network keeps the gate closed then.
    It cannot cost nothing: always yes would be perfect.
    """

    OWN: float = 0.6
    OTHERS: float = 0.3
    NOISE_OWN: float = 0.5  # for the noise network, which has only voices to refuse

    OFF: tuple[str, ...] = (
        "opening_penalty", "open_time_penalty", "whisper_power", "singing_power", "kinds_power",
        "resonance_bonus", "neurons_acceptable_min", "neurons_goldilocks_min",
        "links_acceptable_min", "links_goldilocks_min",
    )

    @staticmethod
    def s_Make(
        rule: TrainingRating, own: float = OWN, others: float = OTHERS,
        goals: StepGoals | None = None, points: PointScheme | None = None,
    ) -> TrainingRating:
        """Return the rule for a specialist, made from the user's rule and what counts for it.

        With the goals of its stage it is judged by the points for them; points says how
        the goals share them, and the curve of a goal.
        """
        try:
            values = rule.m_to_dict()
            values.update(dict.fromkeys(SpecialistRule.OFF, 0.0))
            values.update(own_share=own, others_share=min(others, 1.0 - own))
            for name in StepGoals.SPECIALIST:
                values[f"goal_{name}"] = getattr(goals, f"m_{name}", 0.0) / StepGoals.MOST
                if points is not None:
                    values[f"points_{name}"] = points.m_split[name]
            parts = len(VoiceKind)
            for edge in ("goldilocks_max", "acceptable_max"):
                neurons, links = values[f"neurons_{edge}"], values[f"links_{edge}"]
                # every specialist's answer becomes a hidden neuron as well
                left = (neurons - SpecialistReadout.NEW_NEURONS) // parts - 1
                values[f"neurons_{edge}"] = max(1.0, left)
                values[f"links_{edge}"] = max(1.0, (links - SpecialistReadout.NEW_LINKS) // parts)
            if points is not None:
                values["points_curve"] = points.m_curve.m_to_list()
                values["points_rewards"] = points.m_rewards.m_to_list()
            made = TrainingRating()
            made.m_from_dict(values)
            return made
        except Exception as exc:
            raise ValueError(f"no rule for specialists: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Sizes(rule: TrainingRating, values: dict[str, float]) -> dict[str, float]:
        """Return RoundClock's values with the sizes a copied GRU may have as a specialist."""
        try:
            most = {RoundClock.NEURONS_MAX: rule.m_neurons_acceptable_max,
                    RoundClock.LINKS_MAX: rule.m_links_acceptable_max}
            least = {RoundClock.NEURONS_MIN: values[RoundClock.NEURONS_MIN] // len(VoiceKind),
                     RoundClock.LINKS_MIN: values[RoundClock.LINKS_MIN] // len(VoiceKind)}
            return {**values, **most, **{name: max(1.0, value) for name, value in least.items()}}
        except Exception as exc:
            raise ValueError(f"no sizes for specialists: {exc}") from exc
        finally:
            pass
