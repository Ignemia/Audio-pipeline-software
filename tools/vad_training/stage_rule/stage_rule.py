"""The rule by which the networks of a sound are judged in their stage."""

from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_rating import TrainingRating


class StageRule:
    """Made from what the user has set by now, so it can differ from the one of a training."""

    @staticmethod
    def s_Of(home: StepFolder, scheme: str = StudioSettings.STAGE) -> TrainingRating:
        """Return the rule for a step of a sound; scheme is StudioSettings.STAGE or GRU."""
        try:
            program = StepFolder.s_Program(home.m_round)
            if program is None:
                raise ValueError(f"nothing was ordered in {home.m_path}")
            sound = program.m_sounds[home.m_column]
            return SpecialistRule.s_Make(
                TrainingRating.s_Load(home.m_root.parent), sound.m_own, sound.m_others,
                home.m_planned().m_goals, StudioSettings(home.m_root).m_scheme(scheme),
            )
        except Exception as exc:
            raise ValueError(f"no rule for {home.m_path}: {exc}") from exc
        finally:
            pass
