"""The folder of one step of a program: <runs>/specialists/round<N>/<column>/step<K>."""

import json
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.training_program import TrainingProgram


class StepFolder:
    """What was ordered (step.json) and, once it is complete, what came of it (done.json)."""

    PROGRAM: str = "program.json"  # in the round's folder
    STEP: str = "step.json"
    DONE: str = "done.json"
    PREFIX: str = "step"

    def __init__(self, folder: Path) -> None:
        """Bind the folder, which need not exist yet."""
        try:
            self.m_path: Path = Path(folder)
            self.m_column: str = self.m_path.parent.name
            self.m_round: Path = self.m_path.parent.parent
            self.m_root: Path = self.m_round.parent
            self.m_number: int = int(self.m_path.name.removeprefix(self.PREFIX))
        except ValueError as exc:
            raise ValueError(f"{folder} is not the folder of a step") from exc
        finally:
            pass

    @staticmethod
    def s_Of(round_folder: Path, column: str, number: int) -> "StepFolder":
        """Return the folder of a column in the given round of the program, counted from 1."""
        try:
            return StepFolder(Path(round_folder) / column / f"{StepFolder.PREFIX}{number}")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Json(path: Path) -> dict[str, Any] | None:
        """Return a file's content, None when there is none or it is damaged."""
        try:
            return dict(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            return None
        finally:
            pass

    @staticmethod
    def s_Store(path: Path, content: dict[str, Any]) -> Path:
        """Write a file whole."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            return EvolutionRunFolder.s_Write(path, json.dumps(content, indent=1).encode("utf-8"))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Program(round_folder: Path) -> TrainingProgram | None:
        """Return the program of a round, None for a round from before there were programs."""
        try:
            raw = StepFolder.s_Json(Path(round_folder) / StepFolder.PROGRAM)
            return None if raw is None else TrainingProgram.s_FromDict(raw)
        except ValueError:
            return None
        finally:
            pass

    def m_order(self, step: ProgramStep) -> bool:
        """Write down what this step has to do; later changes of the program do not reach it."""
        try:
            if self.m_step() is not None:
                return False
            self.s_Store(self.m_path / self.STEP, step.m_to_dict())
            return True
        except Exception:
            raise
        finally:
            pass

    def m_step(self) -> ProgramStep | None:
        """Return what was ordered, None before the step began."""
        try:
            raw = self.s_Json(self.m_path / self.STEP)
            return None if raw is None else ProgramStep.s_FromDict(raw)
        except ValueError:
            return None
        finally:
            pass

    def m_finish(self, **facts: Any) -> bool:
        """Note that the step is complete."""
        try:
            return self.s_Store(self.m_path / self.DONE, facts).is_file()
        except Exception:
            raise
        finally:
            pass

    def m_done(self) -> dict[str, Any] | None:
        """Return what the complete step came to, None before that."""
        try:
            return self.s_Json(self.m_path / self.DONE)
        except Exception:
            return None
        finally:
            pass
