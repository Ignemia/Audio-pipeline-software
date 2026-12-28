"""Decides how long a training goes on after its network has reached all goals."""

import math
from dataclasses import replace
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals


class GoalWatch:
    """Without a least time and without generations after the goals a training ends at once.

    With both set it ends at the first of them, or only after both, as the step says. When the
    goals are reached after the least time has passed, that one no longer counts and the
    generations are trained. A training may take longer than its round for them.

    When the goals were reached is noted in the training's folder, so it survives a stop.
    """

    FILE: str = "goals.json"
    MINUTE: float = 60.0

    def __init__(self, home: StepFolder, sized: bool = True) -> None:
        """Bind a training; sized: its networks have a size, which a GRU has not."""
        try:
            self.__m_home: StepFolder = home
            self.__m_sized: bool = sized
            self.__m_holds: bool = False
            self.m_words: str = ""  # which goals were reached
        except Exception as exc:
            raise RuntimeError("Failed to initialize GoalWatch") from exc
        finally:
            pass

    @staticmethod
    def s_Note(folder: Path) -> dict[str, float]:
        """Return in which generation and after how many seconds the goals were reached."""
        try:
            raw = StepFolder.s_Json(Path(folder) / GoalWatch.FILE) or {}
            return {name: float(raw[name]) for name in ("generation", "trained")} if raw else {}
        except (KeyError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, {})
        finally:
            pass

    @staticmethod
    def s_Rest(
        step: ProgramStep, note: dict[str, float], generation: float, trained: float
    ) -> tuple[float | None, float | None]:
        """Return the seconds and the generations that are left; None: that one does not count."""
        try:
            least = GoalWatch.MINUTE * step.m_least
            seconds = max(0.0, least - trained) if step.m_least else None
            made = generation - note["generation"]
            more = max(0.0, step.m_more - made) if step.m_more else None
            if seconds is not None and more is not None and not step.m_both and (
                note["trained"] >= least
            ):
                seconds = None
            return seconds, more
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Left(
        step: ProgramStep, note: dict[str, float], generation: float, trained: float
    ) -> float:
        """Return the seconds left, by how long a generation took so far."""
        try:
            seconds, more = GoalWatch.s_Rest(step, note, generation, trained)
            pace = trained / max(1.0, generation)
            known = [left for left in (seconds, None if more is None else more * pace)
                     if left is not None]
            return (max(known) if step.m_both else min(known)) if known else 0.0
        except Exception:
            raise
        finally:
            pass

    def m_look(self, facts: dict[str, Any], generation: int, trained: float) -> bool:
        """Return whether the training may end now, after a generation; trained in seconds."""
        try:
            step, path = self.__m_home.m_planned(), self.__m_home.m_path / self.FILE
            goals = step.m_goals
            if not self.__m_sized:
                goals = replace(goals, m_neurons=0.0, m_links=0.0, m_price=0.0)
            values = StepGoals.s_Values(facts, price=StageRule.s_Price(self.__m_home.m_root))
            self.__m_holds = False
            if not facts or not goals.m_is_met(values):
                EvolutionRunFolder.s_Delete(path)  # the goals may have become higher
                return False
            note = self.s_Note(self.__m_home.m_path)
            if not note:
                note = {"generation": float(generation), "trained": float(trained)}
                StepFolder.s_Store(path, note)
                AppLog.s_Info("all goals are reached", generation=generation, values=values)
                print(f"all goals are reached: {goals.m_words(values)}", flush=True)
            self.m_words = goals.m_words(values)
            left = self.s_Left(step, note, generation, max(trained, math.ulp(1.0)))
            self.__m_holds = left > 0.0
            return not self.__m_holds
        except Exception as exc:
            AppLog.s_Failed(exc, "the goals cannot be watched")
            return False
        finally:
            pass

    def m_holds(self) -> bool:
        """Return whether the training has to go on even when the time of its round is over."""
        try:
            return self.__m_holds
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
