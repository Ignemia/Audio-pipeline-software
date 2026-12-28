"""How a GRU is judged: it teaches HYBRID to let every voice through and to name its kind."""

from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.training_rating import TrainingRating


class TeacherRating(TrainingRating):
    """Score = weighted geometric mean of heard and the right kind, less a cut for noise.

    heard is the geometric mean of the speech, whispers and singing let through at the app's own
    setting. A GRU need not tell a whisper from noise: HYBRID learns that. So noise costs little,
    but a GRU that lets through more than the limit has stopped trying: such a version is never
    kept as the best one. Limit and cost are values of the rule (gru_noise_...), the others are
    those of the Rating tab.
    """

    KIND: str = "gru"
    CALM: float = 0.8  # of the limit: training steers back from here, so it stays below it
    HELPER: str = "a GRU only teaches HYBRID"

    @staticmethod
    def s_Is(spec: dict[str, Any]) -> bool:
        """True for a run that only helps: it is never the best network."""
        try:
            return spec.get("kind", spec.get("method")) == TeacherRating.KIND
        except AttributeError as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    @staticmethod
    def s_LoadFor(folder: Path, spec: dict[str, Any]) -> TrainingRating:
        """Return the rule stored in a folder in the form that a run is judged by."""
        try:
            rule = TrainingRating.s_Load(folder)
            if not TeacherRating.s_Is(spec):
                return rule
            teacher = TeacherRating()
            teacher.m_from_dict(rule.m_to_dict())
            return teacher
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, TeacherRating())
        finally:
            pass

    def m_is_loud(self, facts: dict[str, Any]) -> bool:
        """True when too much noise is let through for this version to go on."""
        try:
            loud = float(facts["open_noise"]) >= self.m_gru_noise_most
            return loud and not self.m_is_specialist()
        except (KeyError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, True)
        finally:
            pass

    def m_noise_cut(self, share: float) -> float:
        """Return the share of the score lost: little up to the limit, then the full penalty."""
        try:
            over = self.m_open_time_penalty * max(0.0, share - self.m_gru_noise_most)
            return self.m_gru_noise_cost * min(1.0, share / self.m_gru_noise_most) + over
        except Exception as exc:
            raise ValueError(f"noise cannot be weighed: {exc}") from exc
        finally:
            pass

    def m_rate(self, facts: dict[str, Any]) -> float:
        """Return how useful this GRU is as a teacher, 0 to 1."""
        try:
            if self.m_is_specialist():  # it answers the one question itself
                return super().m_rate(facts)
            power = self.m_speech_power / len(self.KINDS)
            score = self.s_Mean(
                [(facts[f"open_{kind}"], power) for kind in self.KINDS] + self.m_kind_parts(facts)
            )
            left = 1.0 - self.m_noise_cut(float(facts["open_noise"]))
            return min(1.0, float(score * max(self.LEAST_LEFT, left) * self.m_bonus(facts)))
        except (KeyError, TypeError) as exc:
            return AppLog.s_Expected(exc, 0.0)  # measured before these numbers existed
        finally:
            pass

    def m_problems(self, facts: dict[str, Any]) -> list[str]:
        """A GRU is never accepted as the final network."""
        try:
            if self.m_is_loud(facts) and "open_noise" in facts:
                share = f"noise {facts['open_noise']:.0%}, must stay below "
                share += f"{self.m_gru_noise_most:.0%}"
                return [self.HELPER, share]
            return [self.HELPER]
        except Exception as exc:
            return AppLog.s_Handled(exc, [self.HELPER])
        finally:
            pass
