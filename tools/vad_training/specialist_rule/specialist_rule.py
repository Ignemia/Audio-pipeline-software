"""The rating of a network that answers one question."""

from src.dsp_core import VoiceKind
from tools.vad_training.specialist_readout import SpecialistReadout
from tools.vad_training.training_rating import TrainingRating


class SpecialistRule:
    """Only telling its sound from everything else counts, and the size.

    A quarter of the size that the user's rule allows, less what the joining adds. So four
    specialists within their limits make one network within the user's.
    """

    OFF: tuple[str, ...] = (
        "opening_penalty", "open_time_penalty", "whisper_power", "singing_power", "kinds_power",
        "resonance_bonus", "neurons_acceptable_min", "neurons_goldilocks_min",
        "links_acceptable_min", "links_goldilocks_min",
    )

    @staticmethod
    def s_Make(rule: TrainingRating) -> TrainingRating:
        """Return the rule for each of the four, made from the user's rule."""
        try:
            values = rule.m_to_dict()
            values.update(dict.fromkeys(SpecialistRule.OFF, 0.0))
            parts = len(VoiceKind)
            for edge in ("goldilocks_max", "acceptable_max"):
                neurons, links = values[f"neurons_{edge}"], values[f"links_{edge}"]
                # every specialist's answer becomes a hidden neuron as well
                left = (neurons - SpecialistReadout.NEW_NEURONS) // parts - 1
                values[f"neurons_{edge}"] = max(1.0, left)
                values[f"links_{edge}"] = max(1.0, (links - SpecialistReadout.NEW_LINKS) // parts)
            made = TrainingRating()
            made.m_from_dict(values)
            return made
        except Exception as exc:
            raise ValueError(f"no rule for specialists: {exc}") from exc
        finally:
            pass
