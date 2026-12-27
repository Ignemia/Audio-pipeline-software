"""Where a program stands: which goals are reached, and what trains next."""

from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.smaller_round import SmallerRound
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram


class ProgramProgress:
    """Reads the folders once, when it is made; nothing is written.

    A network repeats its step until the best one of its sound reaches the goals. The stage is
    over when all of its networks are. A joined network that misses its goals sends every sound of
    the stage into another round, because only they can make it better.

    When a sound's network reaches its goals, one more round makes it smaller, unless its size
    costs nothing. A better network that comes later gets such a round of its own.

    A network that was started over trains its earlier stages again, beside the others.
    """

    MET: str = "met"
    ONCE: str = "once"  # nothing was asked: it trained, that is all
    LIMIT: str = "limit"  # as many rounds as allowed
    FAILED: str = "failed"
    PASSED: str = "passed"  # a later stage has begun
    GIVEN_UP: tuple[str, ...] = (LIMIT, FAILED)
    LEAST_COST: float = 0.1  # percent of the points; a size that costs less is small enough
    FAILS: int = 3  # rounds in a row that failed; then it is left as it is

    def __init__(self, round_folder: Path, program: TrainingProgram) -> None:
        """Read what every network has trained so far."""
        try:
            self.__m_folder: Path = Path(round_folder)
            self.__m_program: TrainingProgram = program
            self.__m_homes: dict[str, list[StepFolder]] = {
                column: StepFolder.s_All(self.__m_folder, column) for column in program.COLUMNS
            }
            self.__m_done: dict[str, dict[str, Any] | None] = {
                str(home.m_path): home.m_done()
                for homes in self.__m_homes.values() for home in homes
            }
            told = {sound: EvolutionRunFolder(self.__m_folder / sound).m_read_status()
                    for sound in program.SOUNDS}
            self.__m_best: dict[str, dict[str, float | None]] = {
                sound: StepGoals.s_Values(status.get("facts") or {})
                for sound, status in told.items()
            }
            self.__m_from: dict[str, str] = {
                sound: str(status.get("step", "")) for sound, status in told.items()}
            self.__m_anew: dict[str, int] = StepFolder.s_Anew(self.__m_folder)
            self.m_stage: int = self.__m_find_stage()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ProgramProgress: {exc}") from exc
        finally:
            pass

    def m_homes(self, stage: int, column: str) -> list[StepFolder]:
        """Return the rounds of a network in a stage, the oldest first."""
        try:
            return [home for home in self.__m_homes[column] if home.m_stage == stage]
        except Exception:
            raise
        finally:
            pass

    def m_facts(self, home: StepFolder) -> dict[str, Any] | None:
        """Return what a round came to, None before its end."""
        try:
            return self.__m_done.get(str(home.m_path))
        except Exception:
            raise
        finally:
            pass

    def __m_ended(self, stage: int, column: str) -> list[StepFolder]:
        """Return the rounds that are complete."""
        try:
            return [home for home in self.m_homes(stage, column) if self.m_facts(home) is not None]
        except Exception:
            raise
        finally:
            pass

    def m_values(self, stage: int, column: str) -> dict[str, float | None]:
        """Return what the goals are held against: the best of a sound, else the newest network."""
        try:
            if column in self.__m_best:
                return self.__m_best[column]
            ended = self.__m_ended(stage, column)
            if not ended:
                return StepGoals.s_Values({})
            done = self.m_facts(ended[-1]) or {}
            return StepGoals.s_Values(done.get("facts") or EvolutionRunFolder(
                ended[-1].m_path).m_read_status().get("facts") or {},
                done.get("rating"), done.get("size"))
        except Exception:
            raise
        finally:
            pass

    def __m_demand(self, stage: int) -> int:
        """Return after how many joinings every sound must have trained again, 0 for none."""
        try:
            joined = TrainingProgram.JOINED
            step = self.__m_program.m_rows[stage - 1].get(joined)
            ended = self.__m_ended(stage, joined)
            if step is None or not ended or not step.m_goals.m_asked() or (
                step.m_goals.m_is_met(self.m_values(stage, joined))
                or 0 < step.m_most <= len(ended)
            ):
                return 0
            return len(ended)
        except Exception:
            raise
        finally:
            pass

    def m_over(self, stage: int, column: str) -> str:
        """Return why a network has nothing left to do in a stage, or an empty text."""
        try:
            step = self.__m_program.m_rows[stage - 1][column]
            homes, ended = self.m_homes(stage, column), self.__m_ended(stage, column)
            sound = column in TrainingProgram.SOUNDS
            met = step.m_goals.m_is_met(self.m_values(stage, column))
            if not homes:  # an earlier stage may have reached it already
                return self.MET if met and sound and not step.m_fresh else ""
            if len(ended) < len(homes):
                return ""
            failed = [bool((self.m_facts(home) or {}).get("failed")) for home in ended]
            if len(failed) >= self.FAILS and all(failed[-self.FAILS :]):
                return self.FAILED
            if not met and 0 < step.m_most <= len(ended):
                return self.LIMIT
            demand = self.__m_demand(stage)
            if column == TrainingProgram.JOINED and demand:
                sounds = [name for name in self.__m_program.m_rows[stage - 1]
                          if name in TrainingProgram.SOUNDS]
                again = any(home.m_after() >= demand for name in sounds
                            for home in self.__m_ended(stage, name))
                stuck = all(self.m_over(stage, name) in self.GIVEN_UP for name in sounds)
                return self.LIMIT if stuck and not again else ""
            if sound and demand and not any(home.m_after() >= demand for home in ended):
                return ""
            if step.m_goals.m_asked():
                return self.MET if met and not self.m_is_large(stage, column) else ""
            return self.ONCE
        except Exception:
            raise
        finally:
            pass

    def m_is_large(self, stage: int, column: str) -> bool:
        """Return whether a network that reaches its goals still has its smaller round ahead."""
        try:
            step = self.__m_program.m_rows[stage - 1][column]
            if column not in TrainingProgram.SOUNDS or not step.m_shrinks:
                return False
            values = self.m_values(stage, column)
            size = StageRule.s_Size(self.__m_folder.parent, StudioSettings.SINGLE)
            if size.m_cost(values.get("neurons"), values.get("links")) < self.LEAST_COST:
                return False
            ended = self.__m_ended(stage, column)
            since = next((home.m_turn for home in ended
                          if home.m_path.name == self.__m_from[column]), 0)
            return not any(home.m_turn >= since and (home.m_step() or step).m_smaller
                           for home in ended)
        except Exception:
            raise
        finally:
            pass

    def __m_order(self, stage: int, column: str, step: ProgramStep) -> ProgramStep:
        """Return what the next round of a network has to do."""
        try:
            met = step.m_goals.m_is_met(self.m_values(stage, column))
            called = self.__m_demand(stage)  # the joined network needs another round first
            if called and not any(home.m_after() >= called
                                  for home in self.__m_ended(stage, column)):
                return step
            return SmallerRound.s_Step(step) if met and self.m_is_large(stage, column) else step
        except Exception:
            raise
        finally:
            pass

    def __m_find_stage(self) -> int:
        """Return the stage that trains, from 1; one more than there are when all is over."""
        try:
            count = len(self.__m_program.m_rows)
            begun = [stage for stage in range(1, count + 1)
                     if any(self.m_homes(stage, column) for column in self.__m_homes)]
            stage = max(begun, default=1)
            while stage <= count and all(
                self.m_over(stage, column) for column in self.__m_program.m_rows[stage - 1]
            ) and not any(self.__m_behind(column, stage) for column in self.__m_anew):
                stage += 1
            return stage
        except Exception:
            raise
        finally:
            pass

    def __m_behind(self, column: str, now: int) -> int:
        """Return the stage before now that a network that was started over is in, 0 for none.

        A joined network trains only once there: its sounds have gone on to a later stage.
        """
        try:
            if column not in self.__m_anew:
                return 0
            first = max((home.m_stage for home in self.__m_homes[column]), default=1)
            return next((
                stage for stage in range(first, now)
                if column in self.__m_program.m_rows[stage - 1] and not self.m_over(stage, column)
                and (column in TrainingProgram.SOUNDS or not self.__m_ended(stage, column))), 0)
        except Exception:
            raise
        finally:
            pass

    def m_own(self, column: str) -> int:
        """Return the stage that a network is in."""
        try:
            return self.__m_behind(column, self.m_stage) or self.m_stage
        except Exception:
            raise
        finally:
            pass

    def m_is_complete(self) -> bool:
        """True when no stage is left."""
        try:
            return self.m_stage > len(self.__m_program.m_rows)
        except Exception:
            raise
        finally:
            pass

    def m_state(self, stage: int, column: str) -> str:
        """Return why a network is done with a stage, as m_over; earlier stages always are."""
        try:
            over = self.m_over(stage, column)
            if over or stage >= self.m_own(column):
                return over
            goals = self.__m_program.m_rows[stage - 1][column].m_goals
            met = goals.m_is_met(self.m_values(stage, column))
            return self.MET if met and self.m_homes(stage, column) else self.PASSED
        except Exception:
            raise
        finally:
            pass

    def m_next(self, stage: int, column: str) -> StepFolder:
        """Return the round that goes on or begins next."""
        try:
            homes = self.m_homes(stage, column)
            if homes and self.m_facts(homes[-1]) is None:
                return homes[-1]
            return StepFolder.s_Of(self.__m_folder, column, stage, len(homes) + 1)
        except Exception:
            raise
        finally:
            pass

    def m_due(self) -> list[tuple[StepFolder, ProgramStep, int]]:
        """Return what may train now, the first one first, each with its order and "after".

        The sounds do not wait for each other; whoever had fewer rounds goes first. The whole
        network waits for all of them.
        """
        try:
            if self.m_is_complete():
                return []
            steps = [(stage, column, step)
                     for stage, cells in enumerate(self.__m_program.m_stages(), 1)
                     for column, step in cells
                     if stage == self.m_own(column) and not self.m_over(stage, column)]
            sounds = [cell for cell in steps if cell[1] in TrainingProgram.SOUNDS]
            sounds.sort(key=lambda cell: len(self.__m_ended(cell[0], cell[1])))
            return [(self.m_next(stage, column), self.__m_order(stage, column, step),
                     len(self.__m_ended(stage, TrainingProgram.JOINED)))
                    for stage, column, step in (sounds or steps[:1])]
        except Exception:
            raise
        finally:
            pass
