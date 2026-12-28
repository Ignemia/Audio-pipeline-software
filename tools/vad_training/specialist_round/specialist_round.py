"""Plays a training program: four specialists, stage after stage, and the whole network."""

import subprocess
import time
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.enums import TrainingMethod
from tools.vad_training.evaluation_change import EvaluationChange
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.goal_watch import GoalWatch
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.gpu_priority import GpuPriority
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.network_assembler import NetworkAssembler
from tools.vad_training.network_restart import NetworkRestart
from tools.vad_training.process_end import ProcessEnd
from tools.vad_training.program_change import ProgramChange
from tools.vad_training.program_progress import ProgramProgress
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.sound_trainer import SoundTrainer
from tools.vad_training.stage_pause import StagePause
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import (
    Queue_Beat,
    Queue_Claim,
    Queue_Close,
    Queue_Has_Room,
    Queue_Keep_Awake,
    Queue_Read,
    Queue_Spawn,
)


class SpecialistRound:
    """Lives in <runs>/specialists, so nothing of the normal rounds is touched.

    Every started program has a folder round<N> with its own copy of the program. Each
    training is a process of its own; this one only starts what ProgramProgress says is due.
    Goals and settings may be changed until a stage is over; a training that has begun keeps its
    settings, but ends as soon as the goals of its step are reached.
    """

    FOLDER: str = TrainingRunQueue.SPECIALISTS
    RUNNERS: int = 3
    ATTEMPTS: int = 2  # a step that crashed starts once more
    COMMAND: str = "step"
    FINISHED: str = "finished"
    WAITING: str = "waiting"
    AGAIN: str = "again"  # its goals are not reached, the next round has not begun
    AT_WORK: tuple[str, ...] = ("running", "paused")
    BUSY: str = "The normal rounds are training. Stop them first: both together are too much."

    def __init__(self, store: EvolutionRunStore, data_dir: Path) -> None:
        """Bind the normal runs, whose best network and rules are used, and the scenes."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_data: Path = Path(data_dir).resolve()
            self.m_root: Path = store.m_root.resolve() / self.FOLDER
            self.__m_own: EvolutionRunStore = EvolutionRunStore(self.m_root)
            self.__m_repo: Path = Path(__file__).resolve().parents[3]
            self.__m_active: dict[str, subprocess.Popen[bytes]] = {}
            self.__m_tries: dict[str, int] = {}
            self.__m_pause: StagePause = StagePause(self.m_root)
            self.__m_ending: set[str] = set()
            self.__m_change: EvaluationChange = EvaluationChange(self.m_root)
            self.m_restart: NetworkRestart = NetworkRestart(self.m_root)
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpecialistRound") from exc
        finally:
            pass

    def m_folder(self) -> Path | None:
        """Return the folder of the newest program, None before the first one."""
        try:
            path = self.m_root / EvolutionRunStore.PHASES_FILE
            return self.m_root / f"round{self.__m_own.m_get_round()}" if path.is_file() else None
        except Exception as exc:
            return AppLog.s_Handled(exc, None)
        finally:
            pass

    def m_program(self) -> TrainingProgram | None:
        """Return the newest started program as it is played."""
        try:
            folder = self.m_folder()
            return None if folder is None else StepFolder.s_Program(folder)
        except Exception as exc:
            return AppLog.s_Handled(exc, None)
        finally:
            pass

    def m_known(self) -> set[str]:
        """Return the sounds that have a network from any program so far."""
        try:
            folder = self.m_folder()
            if folder is None:
                return set()
            return {sound for sound in TrainingProgram.SOUNDS
                    if MethodHandover.s_Find(folder, sound) is not None}
        except Exception as exc:
            return AppLog.s_Handled(exc, set())
        finally:
            pass

    def m_progress(self) -> ProgramProgress | None:
        """Return where the newest program stands."""
        try:
            folder, program = self.m_folder(), self.m_program()
            if folder is None or program is None:
                return None
            return ProgramProgress(folder, program)
        except Exception:
            raise
        finally:
            pass

    def m_rows(self) -> list[dict[str, dict[str, Any]]]:
        """Return for every stage of the newest program its networks by column, as they stand."""
        try:
            progress, program = self.m_progress(), self.m_program()
            if progress is None or program is None:
                return []
            return [
                {column: self.__m_row(progress, stage, column, step) for column, step in steps}
                for stage, steps in enumerate(program.m_stages(), 1)
            ]
        except (OSError, RuntimeError, ValueError) as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def __m_row(
        self, progress: ProgramProgress, stage: int, column: str, step: ProgramStep
    ) -> dict[str, Any]:
        """Return what the window shows for a network in a stage: the row of its newest round.

        over says why it has nothing left to do; values are what its goals are held against, of
        the training network while one trains.
        """
        try:
            homes, over = progress.m_homes(stage, column), progress.m_state(stage, column)
            home = homes[-1] if homes else progress.m_next(stage, column)
            row = self.m_read(home, step)
            values, working = progress.m_values(stage, column), row["state"] in self.AT_WORK
            if working and row["facts"] and column in TrainingProgram.SOUNDS:
                values = StepGoals.s_Values(row["facts"])
            if over:
                row.update(state=self.FINISHED, progress=1.0)
            elif homes and row["done_facts"] is not None:  # its next round has not begun
                row.update(state=self.AGAIN, progress=0.0)
            row.update(step=step, over=over, homes=homes, values=values, round=len(homes),
                       reached=GoalWatch.s_Note(home.m_path) if working else {})
            return row
        except Exception as exc:
            raise ValueError(f"stage {stage}, {column} cannot be read: {exc}") from exc
        finally:
            pass

    def m_read(self, home: StepFolder, step: ProgramStep | None = None) -> dict[str, Any]:
        """Return the run's row of one training, and right, 0 to 1."""
        try:
            step, done = home.m_step() or step or ProgramStep(), home.m_done()
            path, gru = home.m_path, home.m_path / NetworkAssembler.GRU
            if done is None and gru.is_dir():
                path = gru  # the joined network is complete, its copy still trains
            kind = "hybrid" if step.m_method == TrainingMethod.JOIN else step.m_method.value
            title = TrainingProgram.TITLES[TrainingProgram.COLUMNS.index(home.m_column)]
            row = self.__m_store.m_read_run({
                "name": f"{title}, {home.m_name()}", "folder": str(path), "kind": kind,
                "minutes": step.m_minutes,
            })
            row.update(step=step, column=home.m_column, done_facts=done, home=home)
            if done is not None:
                row.update(state=self.FINISHED, progress=1.0, seconds_left=0.0)
            elif row["state"] == self.FINISHED:
                row["state"], row["at"] = "running", "copying it into a small network"
            facts = row["facts"]
            if home.m_column in TrainingProgram.SOUNDS:
                row["rating"] = TrainingRating.s_Opening(facts) if facts else None
            right = (done or {}).get("right", row["rating"])
            row["right"] = (done or {}).get("rating", right)
            return row
        except Exception as exc:
            raise ValueError(f"{home.m_path} cannot be read: {exc}") from exc
        finally:
            pass

    def m_is_complete(self) -> bool:
        """True when nothing of the newest program is left to do."""
        try:
            progress = self.m_progress()
            return progress is not None and progress.m_is_complete()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_is_active(self) -> bool:
        """True while the round's process is at work."""
        try:
            state = Queue_Read(self.m_root / TrainingRunQueue.STATE_FILE)
            silent = time.time() - float(state.get("updated", 0.0))
            return silent < TrainingRunQueue.ALIVE_SECONDS
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def m_plan(self, program: TrainingProgram) -> Path:
        """Make a folder for a program that starts from its beginning; returns it."""
        try:
            before = self.m_folder()
            number = 1 if before is None else self.__m_own.m_get_round() + 1
            folder = self.m_root / f"round{number}"
            StudioSettings(self.m_root).m_take_methods(self.__m_store.m_root)
            StepFolder.s_Store(folder / StepFolder.PROGRAM, program.m_to_dict())
            StepFolder.s_Store(
                self.m_root / EvolutionRunStore.PHASES_FILE, {"round": number, "phases": []}
            )
            return folder
        except Exception as exc:
            raise ValueError(f"no program can be planned: {exc}") from exc
        finally:
            pass

    def m_change(self, program: TrainingProgram) -> str:
        """Change stages that are not over; returns why that is not possible, or an empty text."""
        try:
            folder, now = self.m_folder(), self.m_program()
            if folder is None or now is None:
                return "No program was started yet."
            return ProgramChange.s_Try(folder, now, program, self.m_known())
        except Exception as exc:
            return AppLog.s_Handled(exc, f"The program was not changed: {exc}")
        finally:
            pass

    def m_start(self, runners: int, program: TrainingProgram, again: bool = False) -> str:
        """Window: go on with the newest program, or begin the given one; returns why not, or "".

        It goes on when that program has the same name and something left to do, unless again is
        set.
        """
        try:
            if self.m_is_active():
                return "The specialists are training already."
            rows = [row for _, group in self.__m_store.m_read_phases() for row in group]
            if TrainingRunQueue(self.__m_store, self.__m_data).m_is_active() or any(
                row["state"] in self.AT_WORK for row in rows
            ):
                return self.BUSY
            problem = program.m_problem(self.m_known())
            if problem:
                return problem
            now = self.m_program()
            same = not again and now is not None and now.m_name == program.m_name
            if same:
                was = self.m_is_complete()
                problem = self.m_change(program)
                if problem and not was:
                    return problem
                same = not problem and not self.m_is_complete()
            if not same:
                self.m_plan(program)
            self.__m_pause.m_go_on(not same)
            EvolutionRunFolder.s_Delete(self.m_root / TrainingRunQueue.STOP_FILE)
            Queue_Beat(self.m_root / TrainingRunQueue.STATE_FILE)  # active from now on
            with open(self.m_root / "queue.log", "ab") as log:
                Queue_Spawn(self.__m_command(self.FOLDER, "--runners", str(runners)),
                            self.__m_repo, log)
            return ""
        except Exception as exc:
            return AppLog.s_Handled(exc, f"Could not start: {exc}")
        finally:
            pass

    def m_stop(self) -> bool:
        """End every training at once; it goes on from its last complete generation."""
        try:
            (self.m_root / TrainingRunQueue.STOP_FILE).write_text("stop", encoding="utf-8")
            for row in (row for steps in self.m_rows() for row in steps.values()):
                if row["state"] in self.AT_WORK:
                    ProcessEnd.s_End(row["home"].m_path, "you stopped the specialists")
            for run in self.__m_active.values():  # also one that has not written anything yet
                run.kill()
            return True
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_command(self, command: str, *more: str) -> list[str]:
        """Return the command line of one of this round's processes."""
        try:
            return [TrainingRunQueue.s_Python(), str(self.__m_repo / TrainingRunQueue.CLI),
                    command, "--data", str(self.__m_data), "--run",
                    str(self.__m_store.m_root.resolve()), *more]
        except Exception:
            raise
        finally:
            pass

    def m_run(self, runners: int) -> int:
        """The round's process: start one step after the other; returns the exit code."""
        state, mine = self.m_root / TrainingRunQueue.STATE_FILE, False
        try:
            mine = Queue_Claim(state, TrainingRunQueue.ALIVE_SECONDS)
            if not mine:
                print("the specialists are training already")
                return 1
            Queue_Keep_Awake()
            values = RoundClock(self.__m_own).m_get()
            governor = GpuGovernor()
            governor.m_set_limit(values[RoundClock.CARD] / 100.0)
            while True:
                Queue_Beat(state, sorted(self.__m_active))
                self.__m_close_ended()
                if (self.m_root / TrainingRunQueue.STOP_FILE).is_file():
                    self.m_stop()
                    if not self.__m_active:
                        return 0
                    time.sleep(TrainingRunQueue.CHECK_SECONDS)
                    continue
                if self.m_restart.m_make_way(self.m_folder(), self.__m_active, self.__m_tries):
                    time.sleep(TrainingRunQueue.CHECK_SECONDS)
                    continue
                if self.__m_change.m_asked() and self.__m_make_way():
                    time.sleep(TrainingRunQueue.CHECK_SECONDS)
                    continue
                self.__m_end_early()
                due = self.__m_due(runners)
                now = self.m_progress()
                if now is not None and self.__m_pause.m_is_reached(now.m_stage):
                    due = None
                    if not self.__m_active:
                        return 0 if self.__m_pause.m_finish() else 1
                if due is None and not self.__m_active:
                    return 0 if self.m_is_complete() else 1
                if due is not None and Queue_Has_Room(governor, due, self.__m_active, values):
                    self.__m_begin(due)
                time.sleep(TrainingRunQueue.CHECK_SECONDS)
        except Exception as exc:
            AppLog.s_Failed(exc, "the specialists failed")
            return 1
        finally:
            if mine:
                EvolutionRunFolder.s_Delete(state)

    def __m_close_ended(self) -> bool:
        """Forget processes that have ended; one that crashed no longer counts as training.

        A sound whose step failed for good goes on with the network that it has.
        """
        try:
            for name in [name for name, run in self.__m_active.items() if run.poll() is not None]:
                code, home = self.__m_active.pop(name).poll(), StepFolder(Path(name))
                if home.m_done() is not None:
                    continue
                AppLog.s_Warning("ended before its step was complete", training=name, code=code)
                Queue_Close(home.m_path)
                for part in (SoundTrainer.SMALL, NetworkAssembler.GRU):
                    if (home.m_path / part).is_dir():
                        Queue_Close(home.m_path / part)
                if self.__m_change.m_asked():
                    self.__m_tries[name] = 0  # it stopped for that and did not fail
                stopped = (self.m_root / TrainingRunQueue.STOP_FILE).is_file()
                spent = self.__m_tries.get(name, 0) >= self.ATTEMPTS
                if spent and not stopped and home.m_column in TrainingProgram.SOUNDS and (
                    MethodHandover.s_Find(home.m_round, home.m_column) is not None
                ):
                    home.m_finish(failed=True, better=False)
                    print(f"{home.m_column}, {home.m_name()} failed", flush=True)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_make_way(self) -> bool:
        """After a change of the evaluation: True while trainings that it concerns still stop."""
        try:
            old = self.__m_change.m_old(self.__m_active)
            for name in old:
                ProcessEnd.s_Tell(Path(name), EvolutionRunFolder.STOP, "the evaluation was changed")
                self.__m_tries[name] = 0  # it did not fail
                self.__m_ending.discard(name)
            if not old:
                self.__m_change.m_finish(self.m_folder())
            return bool(old)
        except Exception:
            raise
        finally:
            pass

    def __m_end_early(self) -> bool:
        """End the GRUs of specialists that reach all goals of their step, as GoalWatch says;
        the other methods look at that themselves.
        """
        try:
            for name in [name for name in self.__m_active if name not in self.__m_ending]:
                home, link = StepFolder(Path(name)), EvolutionRunFolder(Path(name))
                status, order = link.m_read_status(), home.m_step()
                if home.m_column not in TrainingProgram.SOUNDS or (
                    status.get("state") not in self.AT_WORK
                    or order is None or order.m_method != TrainingMethod.GRU
                ):
                    continue
                watch = GoalWatch(home, sized=False)
                if watch.m_look(status.get("facts") or {}, int(status.get("generation") or 0),
                                float(status.get("trained_seconds") or 0.0)):
                    self.__m_ending.add(name)
                    link.m_send_command(link.FINISH, f"goals reached: {watch.m_words}")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_due(self, runners: int) -> dict[str, Any] | None:
        """Return the training that starts next, if one may."""
        try:
            progress = self.m_progress()
            if progress is None or len(self.__m_active) >= max(1, runners):
                return None
            first = GpuPriority(self.m_root)
            for home, step, after in sorted(
                progress.m_due(), key=lambda due: first.m_order(due[0].m_column, due[0].m_turn)
            ):
                if self.__m_may_start(home):
                    return {**self.m_read(home, step), "after": after}
            return None
        except Exception:
            raise
        finally:
            pass

    def __m_may_start(self, home: StepFolder) -> bool:
        """True for a step that is not at work and has not failed too often."""
        try:
            name = str(home.m_path)
            return name not in self.__m_active and self.__m_tries.get(name, 0) < self.ATTEMPTS
        except Exception:
            raise
        finally:
            pass

    def __m_begin(self, row: dict[str, Any]) -> bool:
        """Start the process of a step."""
        home: StepFolder = row["home"]
        try:
            name, folder = str(home.m_path), home.m_path
            self.__m_tries[name] = self.__m_tries.get(name, 0) + 1
            folder.mkdir(parents=True, exist_ok=True)
            home.m_order(row["step"], row["after"])
            for path in (folder, folder / SoundTrainer.SMALL, folder / NetworkAssembler.GRU):
                EvolutionRunFolder(path).m_take_commands()  # nothing old may stop a new start
            command = self.__m_command(self.COMMAND)
            command[command.index("--run") + 1] = name
            with open(folder.with_suffix(".log"), "ab") as log:
                self.__m_active[name] = Queue_Spawn(command, self.__m_repo, log)
            print(f"{home.m_column}, {home.m_name()} starts: {row['step'].m_method.value}",
                  flush=True)
            return True
        except Exception as exc:
            AppLog.s_Failed(exc, f"{home.m_column}, {home.m_name()} could not start")
            return False
        finally:
            pass

    @staticmethod
    def s_Work(folder: Path, data_dir: Path) -> int:
        """The process of one step; returns the exit code."""
        try:
            home = StepFolder(Path(folder).resolve())
            GpuPriority.s_Join(home.m_root, home.m_column)
            RunActivity.s_Begin(home.m_path)
            RunActivity.s_Say("starting and reading the sound scenes")
            store = EvolutionRunStore(home.m_root.parent)
            worker = SoundTrainer if home.m_column in TrainingProgram.SOUNDS else NetworkAssembler
            done = worker(store, data_dir, home).m_work()
            print(done.m_get_message(), flush=True)
            return 1 if done.m_is_err() else 0
        except Exception as exc:
            AppLog.s_Failed(exc, "the step failed")
            EvolutionRunFolder(Path(folder)).m_write_status(state="failed")
            return 1
        finally:
            RunActivity.s_Begin(None)
            GpuPriority.s_Join(Path(folder), "")
