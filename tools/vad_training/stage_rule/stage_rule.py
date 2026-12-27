"""The rules by which the networks of a program are judged."""

from pathlib import Path

from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.size_rule import SizeRule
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
            sound, settings = program.m_sounds[home.m_column], StudioSettings(home.m_root)
            goals = home.m_planned().m_goals
            rule = SpecialistRule.s_Make(
                TrainingRating.s_Load(home.m_root.parent), sound.m_own, sound.m_others,
                goals, settings.m_scheme(scheme),
            )
            rule.m_extras = goals.m_extras(
                StageRule.s_Price(home.m_root), settings.m_scheme(StudioSettings.WHOLE))
            return StageRule.s_Size(home.m_root, StudioSettings.SINGLE).m_apply(rule)
        except Exception as exc:
            raise ValueError(f"no rule for {home.m_path}: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Price(root: Path) -> NeuronPrice:
        """Return what the neurons of a network for one voice cost."""
        try:
            return NeuronPrice.s_FromDict(StudioSettings(root).m_get(StudioSettings.PRICE))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Whole(root: Path) -> TrainingRating:
        """Return the rule for combined networks: the user's own, with the size set here."""
        try:
            rule = TrainingRating.s_Load(Path(root).parent)
            return StageRule.s_Size(root, StudioSettings.WHOLE).m_apply(rule)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Size(root: Path, group: str) -> SizeRule:
        """Return what the size costs, for StudioSettings.SINGLE or WHOLE.

        Until it is set it follows the rule of the other window; a single network may have a
        quarter of that.
        """
        try:
            rule = TrainingRating.s_Load(Path(root).parent)
            if group == StudioSettings.SINGLE:
                rule = SpecialistRule.s_Make(rule)
            stored = StudioSettings(root).m_get(StudioSettings.SIZES).get(group)
            return SizeRule.s_FromDict(stored, SizeRule.s_Of(rule))
        except Exception:
            raise
        finally:
            pass
