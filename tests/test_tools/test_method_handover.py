"""A network that never opens does not take the lead from one that hears its sound."""

from pathlib import Path

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_rating import TrainingRating


class TestMethodHandover:
    """Who is handed on to the next step of a sound."""

    def test_hearing_half_of_its_own_sound_counts(self) -> None:
        """A network that was not tested on its sound is not held back."""
        try:
            assert MethodHandover.s_Hears({"open_speech": MethodHandover.HEARS_LEAST})
            assert MethodHandover.s_Hears({}) and MethodHandover.s_Hears({"open_speech": None})
            assert not MethodHandover.s_Hears({"open_speech": 0.0})
            assert not MethodHandover.s_Hears({"open_speech": 0.49})
        except Exception:
            raise
        finally:
            pass

    def test_refusing_everything_takes_no_lead(self, tmp_path: Path) -> None:
        """It has more points than a weak network that works, and still loses to it."""
        try:
            rule = SpecialistRule.s_Make(
                TrainingRating(), goals=StepGoals(m_right=95, m_own=95, m_others=60, m_noise=80)
            )
            shut = {"open_speech": 0.0, "open_others": 0.0, "open_noise": 0.0}
            weak = {"open_speech": 0.6, "open_others": 0.45, "open_noise": 0.25}
            assert rule.m_rate(shut) > rule.m_rate(weak), "or the guard is not needed"
            handover = MethodHandover(
                StepFolder.s_Of(tmp_path / "specialists" / "round1", "speech", 1)
            )
            for number, (facts, better) in enumerate(((shut, True), (weak, True), (shut, False))):
                made = tmp_path / f"made{number}"
                made.mkdir()
                for name in (MethodHandover.MODEL, EvolutionRunFolder.FRONT_RUNNER):
                    (made / name).write_text(str(number), encoding="utf-8")
                EvolutionRunFolder(made).m_write_status(facts=facts)
                assert handover.m_keep(made, rule) == better
        except Exception:
            raise
        finally:
            pass
