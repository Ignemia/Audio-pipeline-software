"""Lets a changed evaluation reach the trainings that run, and the networks that are kept."""

import time
from collections.abc import Iterable
from pathlib import Path

from tools.app_log import AppLog
from tools.vad_training.enums import TrainingMethod
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.network_assembler import NetworkAssembler
from tools.vad_training.sound_trainer import SoundTrainer
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating


class EvaluationChange:
    """The window asks for it in a file. The round's process then stops the trainings whose rule
    is another one now, has the kept networks judged, and lets those trainings go on.
    """

    FILE: str = "evaluation.json"

    def __init__(self, root: Path) -> None:
        """Bind the specialists' folder."""
        try:
            self.__m_root: Path = Path(root)
            self.__m_path: Path = self.__m_root / self.FILE
        except Exception as exc:
            raise RuntimeError("Failed to initialize EvaluationChange") from exc
        finally:
            pass

    def m_asked(self) -> bool:
        """Return whether a change still waits for the trainings to stop."""
        try:
            return self.__m_path.is_file()
        except OSError as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def m_apply(self, folder: Path | None, active: bool) -> int:
        """Window: use the evaluation as it is set now; returns how many best networks changed.

        While a program is active its process does it, which takes until the trainings stopped.
        """
        try:
            if active:
                StepFolder.s_Store(self.__m_path, {"asked": time.time()})
                return 0
            return self.m_judge(folder)
        except Exception as exc:
            raise ValueError(f"the evaluation is not in use: {exc}") from exc
        finally:
            pass

    def m_finish(self, folder: Path | None) -> int:
        """The round's process: judge the kept networks, now that the trainings have stopped."""
        try:
            EvolutionRunFolder.s_Delete(self.__m_path)  # first: another change may come meanwhile
            count = self.m_judge(folder)
            print(f"the evaluation was changed: {count} sounds have another best network",
                  flush=True)
            return count
        except Exception as exc:
            AppLog.s_Failed(exc, "the best networks were not compared again")
            return 0
        finally:
            pass

    def m_old(self, names: Iterable[str]) -> list[str]:
        """Return which of these step folders train by another rule than the one set now."""
        try:
            return [name for name in names if self.m_is_old(StepFolder(Path(name)))]
        except Exception:
            raise
        finally:
            pass

    def m_is_old(self, home: StepFolder) -> bool:
        """Return whether a step trains by another rule than the one set now."""
        try:
            step, small = home.m_step(), home.m_path / SoundTrainer.SMALL
            if home.m_column in TrainingProgram.SOUNDS:
                copying = (small / TrainingRating.FILE).is_file()
                gru = step is not None and step.m_method == TrainingMethod.GRU and not copying
                scheme = StudioSettings.GRU if gru else StudioSettings.STAGE
                used = TrainingRating.s_Load(small if copying else home.m_path)
                return used.m_to_dict() != StageRule.s_Of(home, scheme).m_to_dict()
            if home.m_column == TrainingProgram.COLUMNS[-1]:  # made smaller by the combined rule
                used = TrainingRating.s_Load(home.m_path)
                return (home.m_path / TrainingRating.FILE).is_file() and (
                    used.m_to_dict() != StageRule.s_Whole(home.m_root).m_to_dict())
            gru_folder = home.m_path / NetworkAssembler.GRU
            if not (gru_folder / TrainingRating.FILE).is_file():
                return False  # joining itself takes a moment
            known = TrainingRating.s_Load(gru_folder).m_to_dict()
            limits = StudioSettings(home.m_root).m_teacher()
            return any(known[name] != value for name, value in limits.items())
        except Exception:
            raise
        finally:
            pass

    def m_judge(self, folder: Path | None) -> int:
        """Compare what every complete step kept; returns how many sounds have a new best.

        The facts about a network were measured on scenes that never change, so no network has
        to run again.
        """
        try:
            changed = 0
            if folder is None:
                return 0
            for sound in TrainingProgram.SOUNDS:
                homes = StepFolder.s_All(folder, sound)
                if not homes:
                    continue
                rule, handover = StageRule.s_Of(homes[-1]), MethodHandover(homes[-1])
                better = [
                    handover.m_keep(made, rule) for home in homes if home.m_done() is not None
                    for made in (home.m_path, home.m_path / SoundTrainer.SMALL)
                ]
                changed += any(better)
            return changed
        except Exception:
            raise
        finally:
            pass
