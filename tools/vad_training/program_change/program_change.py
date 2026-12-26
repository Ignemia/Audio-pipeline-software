"""Changes a program that is being played."""

from pathlib import Path

from tools.vad_training.program_progress import ProgramProgress
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_program import TrainingProgram


class ProgramChange:
    """Stages that are over stay as they were; everything else may change."""

    @staticmethod
    def s_Try(folder: Path, now: TrainingProgram, program: TrainingProgram, known: set[str]) -> str:
        """Store a changed program in its round's folder; returns why not, or an empty text."""
        try:
            problem = program.m_problem(known)
            if problem:
                return problem
            if any(folder.glob(f"*/{StepFolder.PREFIX}*")) and program.m_sounds != now.m_sounds:
                return ("What holds for a sound in every stage cannot be changed after the start: "
                        "the networks would hear something else.")
            progress = ProgramProgress(folder, now)
            over = progress.m_stage - 1
            for stage in range(1, over + 1):
                if program.m_rows[stage - 1 : stage] != now.m_rows[stage - 1 : stage]:
                    return (f"Stage {stage} is over and stays as it was. To change it, save the "
                            "program under another name.")
            here = program.m_rows[over] if over < len(program.m_rows) else {}
            for column in () if progress.m_is_complete() else now.m_rows[over]:
                homes = progress.m_homes(over + 1, column)
                if homes and progress.m_facts(homes[-1]) is None and column not in here:
                    return f"Stage {over + 1}, {column}: it has begun already."
            StepFolder.s_Store(folder / StepFolder.PROGRAM, program.m_to_dict())
            return ""
        except Exception:
            raise
        finally:
            pass
