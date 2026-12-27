"""How long a network's round of a program still takes."""

from typing import Any

from tools.vad_training.enums import TrainingMethod
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store.utils import Run_Minutes, Run_Seconds_Left
from tools.vad_training.sound_trainer import SoundTrainer


class RoundTime:
    """After it the next round begins, or the next stage when every goal is reached."""

    MINUTE: float = 60.0
    SOONER: str = "or when all goals are reached"
    LONGER: str = "or goes on if the network still gets better"

    @staticmethod
    def s_Left(row: dict[str, Any]) -> float | None:
        """Return the seconds left of a row of SpecialistRound; None when nobody knows.

        A GRU is copied into a small network after its training, which belongs to its round.
        """
        try:
            step, rest = row["step"], row["rest"]
            if step.m_method != TrainingMethod.GRU or row["state"] not in ("running", "paused"):
                return rest
            whole = RoundTime.MINUTE * step.m_minutes * SoundTrainer.COPY_SHARE
            if row["status"].get("state") != "finished":
                return None if rest is None else rest + whole
            small = EvolutionRunFolder(row["home"].m_path / SoundTrainer.SMALL).m_read_status()
            if not small:
                return whole
            return Run_Seconds_Left({"state": small.get("state"), "status": small})
        except (KeyError, TypeError, AttributeError):
            return None
        finally:
            pass

    @staticmethod
    def s_Short(seconds: float | None) -> str:
        """Return "24 min left" or, for the narrow card, "1:05 h left"; "" for None."""
        try:
            if seconds is None:
                return ""
            if seconds < RoundTime.MINUTE:
                return "under 1 min left"
            minutes = round(seconds / RoundTime.MINUTE)
            hours, rest = divmod(minutes, 60)
            return f"{hours}:{rest:02d} h left" if hours else f"{minutes} min left"
        except (TypeError, ValueError, OverflowError):
            return ""
        finally:
            pass

    @staticmethod
    def s_Words(seconds: float | None, smaller: bool = False) -> str:
        """Return a sentence for the facts beside the drawing; smaller: SmallerRound trains."""
        try:
            if seconds is None:
                return ""
            after = RoundTime.LONGER if smaller else RoundTime.SOONER
            time = "under a minute" if seconds < RoundTime.MINUTE else (
                f"about {Run_Minutes(seconds)}")
            return f"This round ends in {time}, {after}"
        except (TypeError, ValueError):
            return ""
        finally:
            pass
