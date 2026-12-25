"""Plays a training program: four specialists, round after round, then the whole network."""

import subprocess
import time
from pathlib import Path
from typing import Any

from tools.vad_training.enums import TrainingMethod
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.network_assembler import NetworkAssembler
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.sound_trainer import SoundTrainer
from tools.vad_training.step_folder import StepFolder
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

    Every started program has a folder round<N> with its own copy of the program. Each step is a
    process of its own; this one only decides who is next. A round of the program begins when the
    one before is complete. Steps that have not begun may still be changed.
    """

    FOLDER: str = TrainingRunQueue.SPECIALISTS
    RUNNERS: int = 3
    ATTEMPTS: int = 2  # a step that crashed starts once more
    COMMAND: str = "step"
    FINISHED: str = "finished"
    WAITING: str = "waiting"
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
            self.__m_ending: set[str] = set()
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpecialistRound") from exc
        finally:
            pass

    def m_folder(self) -> Path | None:
        """Return the folder of the newest program, None before the first one."""
        try:
            path = self.m_root / EvolutionRunStore.PHASES_FILE
            return self.m_root / f"round{self.__m_own.m_get_round()}" if path.is_file() else None
        except Exception:
            return None
        finally:
            pass

    def m_program(self) -> TrainingProgram | None:
        """Return the newest started program as it is played."""
        try:
            folder = self.m_folder()
            return None if folder is None else StepFolder.s_Program(folder)
        except Exception:
            return None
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
        except Exception:
            return set()
        finally:
            pass

    def m_rows(self) -> list[dict[str, dict[str, Any]]]:
        """Return for every round of the newest program its steps by column, as they stand."""
        try:
            folder, program = self.m_folder(), self.m_program()
            if folder is None or program is None:
                return []
            return [
                {column: self.__m_row(StepFolder.s_Of(folder, column, number), step)
                 for column, step in steps}
                for number, steps in enumerate(program.m_rounds(), 1)
            ]
        except (OSError, ValueError):
            return []
        finally:
            pass

    def __m_row(self, folder: StepFolder, step: ProgramStep) -> dict[str, Any]:
        """Return what the window shows for a step: the run's row, and right, 0 to 1."""
        try:
            step, done = folder.m_step() or step, folder.m_done()
            path, gru = folder.m_path, folder.m_path / NetworkAssembler.GRU
            if done is None and gru.is_dir():
                path = gru  # the joined network is complete, its copy still trains
            kind = "hybrid" if step.m_method == TrainingMethod.JOIN else step.m_method.value
            title = TrainingProgram.TITLES[TrainingProgram.COLUMNS.index(folder.m_column)]
            row = self.__m_store.m_read_run({
                "name": f"{title} {folder.m_number}", "folder": str(path), "kind": kind,
                "minutes": step.m_minutes,
            })
            row.update(step=step, column=folder.m_column, number=folder.m_number, done_facts=done,
                       home=folder)
            if done is not None:
                row.update(state=self.FINISHED, progress=1.0, seconds_left=0.0)
            elif row["state"] == self.FINISHED:
                row["state"], row["at"] = "running", "copying it into a small network"
            facts = row["facts"]
            if folder.m_column in TrainingProgram.SOUNDS:
                row["rating"] = TrainingRating.s_Opening(facts) if facts else None
            right = (done or {}).get("right", row["rating"])
            row["right"] = (done or {}).get("rating", right)
            return row
        except Exception as exc:
            raise ValueError(f"{folder.m_path} cannot be read: {exc}") from exc
        finally:
            pass

    def m_is_complete(self) -> bool:
        """True when nothing of the newest program is left to do."""
        try:
            rows = [row for steps in self.m_rows() for row in steps.values()]
            return all(row["state"] == self.FINISHED for row in rows)
        except Exception:
            return False
        finally:
            pass

    def m_is_active(self) -> bool:
        """True while the round's process is at work."""
        try:
            state = Queue_Read(self.m_root / TrainingRunQueue.STATE_FILE)
            silent = time.time() - float(state.get("updated", 0.0))
            return silent < TrainingRunQueue.ALIVE_SECONDS
        except (TypeError, ValueError):
            return False
        finally:
            pass

    def m_plan(self, program: TrainingProgram) -> Path:
        """Make a folder for a program that starts from its beginning; returns it."""
        try:
            before = self.m_folder()
            number = 1 if before is None else self.__m_own.m_get_round() + 1
            folder = self.m_root / f"round{number}"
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
        """Change what has not begun of the newest program; returns why not, or an empty text."""
        try:
            folder, now = self.m_folder(), self.m_program()
            if folder is None or now is None:
                return "No program was started yet."
            problem = program.m_problem(self.m_known())
            if problem:
                return problem
            if any(folder.glob(f"*/{StepFolder.PREFIX}*")) and program.m_sounds != now.m_sounds:
                return ("What holds for a sound in every round cannot be changed after the start: "
                        "the networks would hear something else.")
            planned = [dict(steps) for steps in program.m_rounds()]
            for path in folder.glob(f"*/{StepFolder.PREFIX}*/{StepFolder.STEP}"):
                begun = StepFolder(path.parent)
                if begun.m_number > len(planned) or (
                    begun.m_column not in planned[begun.m_number - 1]
                ):
                    return f"Round {begun.m_number}, {begun.m_column}: it has begun already."
            StepFolder.s_Store(folder / StepFolder.PROGRAM, program.m_to_dict())
            return ""
        except Exception as exc:
            return f"The program was not changed: {exc}"
        finally:
            pass

    def m_start(self, runners: int, program: TrainingProgram, again: bool = False) -> str:
        """Window: go on with the newest program, or begin the given one; returns why not, or "".

        It goes on when that program has the same name and is not complete, unless again is set.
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
            if (again or now is None or now.m_name != program.m_name or self.m_is_complete()):
                self.m_plan(program)
            else:
                problem = self.m_change(program)
                if problem:
                    return problem
            EvolutionRunFolder.s_Delete(self.m_root / TrainingRunQueue.STOP_FILE)
            Queue_Beat(self.m_root / TrainingRunQueue.STATE_FILE)  # active from now on
            with open(self.m_root / "queue.log", "ab") as log:
                Queue_Spawn(self.__m_command(self.FOLDER, "--runners", str(runners)),
                            self.__m_repo, log)
            return ""
        except Exception as exc:
            return f"Could not start: {exc}"
        finally:
            pass

    def m_stop(self) -> bool:
        """Let every step save itself and end the round's process."""
        try:
            (self.m_root / TrainingRunQueue.STOP_FILE).write_text("stop", encoding="utf-8")
            for steps in self.m_rows():
                for row in steps.values():
                    path = row["home"].m_path
                    if row["state"] in self.AT_WORK or str(path) in self.__m_active:
                        self.s_Tell(path, EvolutionRunFolder.STOP, "you stopped the specialists")
            return True
        except OSError:
            return False
        finally:
            pass

    @staticmethod
    def s_Tell(folder: Path, command: str, reason: str) -> bool:
        """Send a command to whatever part of a step is at work."""
        try:
            for path in (folder, folder / SoundTrainer.SMALL, folder / NetworkAssembler.GRU):
                link = EvolutionRunFolder(path)
                state = link.m_read_status().get("state")
                if state in SpecialistRound.AT_WORK or (
                    path == folder and state != SpecialistRound.FINISHED
                ):
                    link.m_send_command(command, reason)
            return True
        except OSError:
            return False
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
            values = RoundClock(self.__m_store).m_get()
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
                rows = self.m_rows()
                self.__m_end_early(rows)
                due = self.__m_due(rows, runners)
                if due is None and not self.__m_active:
                    return 0 if self.m_is_complete() else 1
                if due is not None and Queue_Has_Room(governor, due, self.__m_active, values):
                    self.__m_begin(due)
                time.sleep(TrainingRunQueue.CHECK_SECONDS)
        except Exception as exc:
            print(f"the specialists failed: {exc}", flush=True)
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
                del self.__m_active[name]
                home = StepFolder(Path(name))
                if home.m_done() is not None:
                    continue
                Queue_Close(home.m_path)
                for part in (SoundTrainer.SMALL, NetworkAssembler.GRU):
                    if (home.m_path / part).is_dir():
                        Queue_Close(home.m_path / part)
                stopped = (self.m_root / TrainingRunQueue.STOP_FILE).is_file()
                spent = self.__m_tries.get(name, 0) >= self.ATTEMPTS
                if spent and not stopped and home.m_column in TrainingProgram.SOUNDS and (
                    MethodHandover.s_Find(home.m_round, home.m_column) is not None
                ):
                    home.m_finish(failed=True, better=False)
                    print(f"{home.m_column}, round {home.m_number} failed and is left out",
                          flush=True)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_end_early(self, rows: list[dict[str, dict[str, Any]]]) -> bool:
        """End the training of steps that are as good as they were asked to be."""
        try:
            for row in [row for steps in rows for row in steps.values()]:
                name, step = str(row["home"].m_path), row["step"]
                if name not in self.__m_active or name in self.__m_ending or not step.m_until:
                    continue
                if row["right"] is not None and 100.0 * row["right"] >= step.m_until:
                    self.__m_ending.add(name)
                    reason = f"right in {step.m_until:g} % was asked for"
                    link = EvolutionRunFolder(row["home"].m_path)
                    if link.m_read_status().get("state") in self.AT_WORK:
                        link.m_send_command(link.FINISH, reason)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_due(
        self, rows: list[dict[str, dict[str, Any]]], runners: int
    ) -> dict[str, Any] | None:
        """Return the step that starts next, if one may."""
        try:
            if len(self.__m_active) >= max(1, runners):
                return None
            for steps in rows:
                left = [row for row in steps.values() if row["state"] != self.FINISHED]
                if not left:
                    continue
                sounds = [row for row in left if row["column"] in TrainingProgram.SOUNDS]
                for row in sounds:
                    if self.__m_may_start(row):
                        return row
                if sounds or self.__m_active:  # the whole network waits for all of them
                    return None
                return left[0] if self.__m_may_start(left[0]) else None
            return None
        except Exception:
            raise
        finally:
            pass

    def __m_may_start(self, row: dict[str, Any]) -> bool:
        """True for a step that is not at work and has not failed too often."""
        try:
            name = str(row["home"].m_path)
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
            home.m_order(row["step"])
            for path in (folder, folder / SoundTrainer.SMALL, folder / NetworkAssembler.GRU):
                EvolutionRunFolder(path).m_take_commands()  # nothing old may stop a new start
            command = self.__m_command(self.COMMAND)
            command[command.index("--run") + 1] = name
            with open(folder.with_suffix(".log"), "ab") as log:
                self.__m_active[name] = Queue_Spawn(command, self.__m_repo, log)
            print(f"{home.m_column}, round {home.m_number} starts: {row['step'].m_method.value}",
                  flush=True)
            return True
        except Exception as exc:
            print(f"{home.m_column}, round {home.m_number} could not start: {exc}", flush=True)
            return False
        finally:
            pass

    @staticmethod
    def s_Work(folder: Path, data_dir: Path) -> int:
        """The process of one step; returns the exit code."""
        try:
            home = StepFolder(Path(folder).resolve())
            store = EvolutionRunStore(home.m_root.parent)
            worker = SoundTrainer if home.m_column in TrainingProgram.SOUNDS else NetworkAssembler
            done = worker(store, data_dir, home).m_work()
            print(done.m_get_message(), flush=True)
            return 1 if done.m_is_err() else 0
        except Exception as exc:
            print(f"the step failed: {exc}", flush=True)
            EvolutionRunFolder(Path(folder)).m_write_status(state="failed")
            return 1
        finally:
            pass
