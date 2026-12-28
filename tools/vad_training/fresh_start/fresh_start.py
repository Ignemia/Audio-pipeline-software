"""What "Start over" does: a program without any network yet, ready to be set and started."""

from tools.app_log import AppLog
from tools.vad_training.legacy_models import LegacyModels
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.stage_pause import StagePause
from tools.vad_training.studio_settings import StudioSettings


class FreshStart:
    """All networks go to the legacy models. Nothing trains until the user presses Start."""

    def __init__(self, special: SpecialistRound) -> None:
        """Bind the specialists' rounds."""
        try:
            self.__m_round: SpecialistRound = special
        except Exception as exc:
            raise RuntimeError("Failed to initialize FreshStart") from exc
        finally:
            pass

    def m_is_possible(self) -> bool:
        """Return whether there are networks to put away and nothing trains."""
        try:
            return not self.__m_round.m_is_active() and bool(
                LegacyModels(self.__m_round.m_root).m_shown())
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_reset(self) -> str:
        """Put the networks away; returns why not, or an empty text.

        The program played last stays, with its goals, as a new one that has not begun.
        """
        try:
            if self.__m_round.m_is_active():
                return "The specialists are training. Stop them first."
            program, root = self.__m_round.m_program(), self.__m_round.m_root
            LegacyModels(root).m_put_away()
            StudioSettings(root).m_set(StudioSettings.NORMAL, False)
            StagePause(root).m_ask(0)
            if program is not None:
                self.__m_round.m_plan(program)
            return ""
        except Exception as exc:
            return AppLog.s_Handled(exc, f"Nothing was reset: {exc}")
        finally:
            pass
