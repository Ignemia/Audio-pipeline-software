"""One training of a program: <runs>/specialists/round<N>/<column>/stage<S>-<round>."""

import json
import secrets
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.training_program import TrainingProgram


class StepFolder:
    """What was ordered (step.json) and, once it is complete, what came of it (done.json)."""

    PROGRAM: str = "program.json"  # in the round's folder
    STEP: str = "step.json"
    DONE: str = "done.json"
    PREFIX: str = "stage"
    SEED: str = "seed.json"  # in the folder of what draws random numbers from it
    SEED_RANGE: int = 2**30  # leaves room below 2**32 for what is added to a seed
    ANEW: str = "anew.json"  # in the round's folder: how often a network began from nothing

    def __init__(self, folder: Path) -> None:
        """Bind the folder, which need not exist yet."""
        try:
            self.m_path: Path = Path(folder)
            self.m_column: str = self.m_path.parent.name
            self.m_round: Path = self.m_path.parent.parent
            self.m_root: Path = self.m_round.parent
            stage, _, turn = self.m_path.name.removeprefix(self.PREFIX).partition("-")
            self.m_stage: int = int(stage)
            self.m_turn: int = int(turn)
        except ValueError as exc:
            raise ValueError(f"{folder} is not the folder of a step") from exc
        finally:
            pass

    @staticmethod
    def s_Of(round_folder: Path, column: str, stage: int, turn: int = 1) -> "StepFolder":
        """Return the folder of a column in a stage and its round there, both from 1."""
        try:
            return StepFolder(Path(round_folder) / column / f"{StepFolder.PREFIX}{stage}-{turn}")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_All(round_folder: Path, column: str) -> list["StepFolder"]:
        """Return everything a column has trained so far, the oldest first."""
        try:
            found = []
            for path in (Path(round_folder) / column).glob(f"{StepFolder.PREFIX}*-*"):
                try:
                    found.append(StepFolder(path))
                except ValueError as exc:
                    AppLog.s_Expected(exc, None)
                    continue  # its log, or a folder that is not ours
            return sorted(found, key=lambda home: (home.m_stage, home.m_turn))
        except OSError as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def m_name(self) -> str:
        """Return in words which training this is."""
        try:
            return f"stage {self.m_stage}, round {self.m_turn}"
        except Exception:
            raise
        finally:
            pass

    def m_seed(self) -> int:
        """Return the seed of this training's random numbers."""
        try:
            return StepFolder.s_Seed(self.m_path)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Seed(folder: Path) -> int:
        """Return the seed kept in a folder, a random one that is drawn when there is none.

        No two trainings share it, also not two sounds or two programs started from nothing, so
        none begins with the networks of another. One that goes on keeps its own.
        """
        try:
            path = Path(folder) / StepFolder.SEED
            kept = StepFolder.s_Json(path)
            if kept is None:
                kept = {"seed": secrets.randbelow(StepFolder.SEED_RANGE)}
                StepFolder.s_Store(path, kept)
            return int(kept["seed"])
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Anew(round_folder: Path) -> dict[str, int]:
        """Return the networks that were started over in a round, and how often."""
        try:
            raw = StepFolder.s_Json(Path(round_folder) / StepFolder.ANEW) or {}
            return {column: int(count) for column, count in raw.items()}
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, {})
        finally:
            pass

    @staticmethod
    def s_Json(path: Path) -> dict[str, Any] | None:
        """Return a file's content, None when there is none or it is damaged."""
        try:
            return dict(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError) as exc:
            return AppLog.s_Expected(exc, None)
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
        except ValueError as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    def m_order(self, step: ProgramStep, after: int = 0) -> bool:
        """Write down what this training has to do; later changes do not reach it.

        after is how often the stage had joined its networks before it.
        """
        try:
            if self.m_step() is not None:
                return False
            AppLog.s_Info("ordered", place=str(self.m_path), step=step.m_to_dict())
            self.s_Store(self.m_path / self.STEP, {**step.m_to_dict(), "after": after})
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
        except ValueError as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    def m_after(self) -> int:
        """Return how often the stage had joined its networks before this training."""
        try:
            return int((self.s_Json(self.m_path / self.STEP) or {}).get("after", 0))
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, 0)
        finally:
            pass

    def m_planned(self) -> ProgramStep:
        """Return the step as the program says now: its goals may change while it trains."""
        try:
            program = self.s_Program(self.m_round)
            rows = [] if program is None else program.m_rows
            planned = rows[self.m_stage - 1] if self.m_stage <= len(rows) else {}
            return planned.get(self.m_column) or self.m_step() or ProgramStep()
        except Exception:
            raise
        finally:
            pass

    def m_finish(self, **facts: Any) -> bool:
        """Note that the step is complete."""
        try:
            AppLog.s_Info("complete", place=str(self.m_path), **facts)
            return self.s_Store(self.m_path / self.DONE, facts).is_file()
        except Exception:
            raise
        finally:
            pass

    def m_done(self) -> dict[str, Any] | None:
        """Return what the complete step came to, None before that."""
        try:
            return self.s_Json(self.m_path / self.DONE)
        except Exception as exc:
            return AppLog.s_Handled(exc, None)
        finally:
            pass
