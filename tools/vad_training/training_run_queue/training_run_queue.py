"""Starts and resumes training runs as their own processes, a few at a time."""

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.design_store import DesignStore
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.hybrid_trainer import HybridTrainer
from tools.vad_training.liked_network_store import LikedNetworkStore
from tools.vad_training.run_measurer import RunMeasurer
from tools.vad_training.training_clock import TrainingClock
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_run_queue.utils import (
    Queue_Arguments,
    Queue_Beat,
    Queue_Claim,
    Queue_Close,
    Queue_Deadline,
    Queue_Is_Blocked,
    Queue_Is_Training,
    Queue_Keep_Awake,
    Queue_Measure_Earlier,
    Queue_Next_Round,
    Queue_Pace,
    Queue_Patience,
    Queue_Read,
    Queue_Second_Chance,
    Queue_Set_Aside,
    Queue_Silent,
    Queue_Spawn,
    Queue_Take,
    Queue_Update_Tried,
)
from tools.vad_training.training_settings import TrainingSettings


class TrainingRunQueue:
    """Works through the plan. Runs are separate processes, so the window may be closed."""

    STATE_FILE: str = "queue.json"
    STOP_FILE: str = "queue.stop"
    UNTIL_FILE: str = "queue.until"
    SLOTS_FILE: str = "queue.slots"
    CLI: str = "tools/vad_training/formant_training_cli/__init__.py"
    CHECK_SECONDS: float = 2.0
    ALIVE_SECONDS: float = 60.0  # a queue that says nothing for so long is gone
    HUNG_SECONDS: float = 900.0
    TROUBLES: int = 30  # so many errors within the span end the queue
    TROUBLE_SPAN: float = 900.0
    OPEN_STATES: tuple[str, ...] = ("waiting", "stopped", "interrupted", "again")

    def __init__(self, store: EvolutionRunStore, data_dir: Path) -> None:
        """Bind the runs and the folder with the training data."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_data: Path = Path(data_dir).resolve()
            self.__m_repo: Path = Path(__file__).resolve().parents[3]
            self.__m_seeder: ChampionSeeder = ChampionSeeder(store)
            # what the queue process knows about its work; the window never uses it
            self.__m_clock: TrainingClock = TrainingClock(0.0)
            self.__m_slots: dict[str, int] = {}
            self.__m_measurer: RunMeasurer = RunMeasurer(self.__m_data / "features")
            self.__m_active: dict[str, subprocess.Popen[bytes]] = {}
            self.__m_translator: subprocess.Popen[bytes] | None = None
            self.__m_translation: Path = Path()
            self.__m_tried: set[str] = set()
            self.__m_repeated: set[str] = set()
            self.__m_sent: set[tuple[str, str]] = set()
            self.__m_ended: set[str] = set()
            self.__m_seen: dict[str, str] = {}
            self.__m_signs: dict[str, tuple[Any, float, float]] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize TrainingRunQueue") from exc
        finally:
            pass

    def m_command(self, row: dict[str, Any]) -> list[str]:
        """Return the command that starts a run, or resumes it from its newest checkpoint."""
        try:
            command = [self.s_Python(), str(self.__m_repo / self.CLI)]
            return command + Queue_Arguments(self.__m_store, self.__m_data, row)
        except Exception as exc:
            raise ValueError(f"run cannot be started: {exc}") from exc
        finally:
            pass

    def m_start_run(self, row: dict[str, Any]) -> subprocess.Popen[bytes]:
        """Start one run now; its messages go to <run>.log."""
        try:
            folder = Path(row["folder"])
            folder.mkdir(parents=True, exist_ok=True)
            method, saved = row["spec"].get("kind", "neat"), folder / HybridTrainer.POPULATION
            fresh = row["state"] == "waiting" or method == "gru"
            if method == "hybrid":  # it continues from its last whole generation
                fresh = fresh or row["state"] == "again" or not saved.is_file()
            if method == "neat" and not EvolutionRunFolder(folder).m_find_checkpoint():
                fresh = True  # it broke off before anything was saved that it could go on from
            if fresh:
                Queue_Set_Aside(folder, method == "neat")
                saved.unlink(missing_ok=True)
            if fresh:  # a continued run keeps the rule it was started with
                TrainingRating.s_Load(self.__m_store.m_root).m_save(folder)
                kind = row["spec"].get("kind", "neat")
                plan = TrainingSettings.s_Load(self.__m_store.m_root, kind, row["name"])
                plan.m_change(row["spec"].get("settings", {}))
                plan.m_save(folder)
                name = self.__m_seeder.m_give(folder, kind)
                if name:
                    print(f"{row['name']} starts from {name}", flush=True)
            EvolutionRunFolder(folder).m_take_commands()  # nothing old may stop a new start
            if method == "neat" and DesignStore(self.__m_store.m_root).m_deliver(
                row["name"], folder
            ):
                print(f"{row['name']} gets your designs", flush=True)
            if method == "neat":
                LikedNetworkStore(self.__m_store.m_root).m_deliver(row["name"], folder)
            with open(folder.with_suffix(".log"), "ab") as log:
                return Queue_Spawn(self.m_command(row), self.__m_repo, log)
        except Exception as exc:
            raise RuntimeError(f"Could not start {row.get('name')}: {exc}") from exc
        finally:
            pass

    def m_start_queue(self, slots: dict[str, int], until: str = "") -> bool:
        """Window: start a background process that works through everything still open.

        False while another one is at work: two would start twice as many runs as wanted.
        """
        try:
            if self.m_is_active():
                return False
            for name in (self.STOP_FILE, self.UNTIL_FILE, self.SLOTS_FILE):
                EvolutionRunFolder.s_Delete(self.__m_store.m_root / name)
            command = [
                self.s_Python(), str(self.__m_repo / self.CLI), "queue",
                "--data", str(self.__m_data), "--run", str(self.__m_store.m_root.resolve()),
                "--slots", ",".join(f"{kind}={count}" for kind, count in slots.items()),
                f"--until={until}",
            ]
            Queue_Beat(self.__m_store.m_root / self.STATE_FILE)  # it counts as active from now on
            with open(self.__m_store.m_root / "queue.log", "ab") as log:
                Queue_Spawn(command, self.__m_repo, log)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop_all(self, why: str = "you stopped all training") -> bool:
        """End the queue and let every active run save and stop; why is shown with the run."""
        try:
            root = self.__m_store.m_root
            (root / self.STOP_FILE).write_text("stop", encoding="utf-8")
            starting = {*Queue_Read(root / self.STATE_FILE).get("active", []), *self.__m_active}
            for _, rows in self.__m_store.m_read_phases():
                for row in rows:
                    begun = row["folder"] in starting and row["state"] != "finished"
                    if begun or row["state"] in ("running", "paused"):
                        link = EvolutionRunFolder(Path(row["folder"]))
                        link.m_send_command(link.STOP, why)
            for folder in (root / ChampionSeeder.FOLDER).glob("*/"):
                link = EvolutionRunFolder(folder)
                if link.m_read_status().get("state") == "running":
                    link.m_send_command(link.STOP, why)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_change_deadline(self, until: str) -> float:
        """Window: give the working queue another limit, counted from now (see s_Deadline)."""
        try:
            deadline = self.s_Deadline(until)
            path = self.__m_store.m_root / self.UNTIL_FILE
            EvolutionRunFolder.s_Write(path, str(deadline).encode("utf-8"))
            return deadline
        except ValueError:
            raise
        finally:
            pass

    def m_change_slots(self, slots: dict[str, int]) -> bool:
        """Window: give the working queue other numbers of runners."""
        try:
            path = self.__m_store.m_root / self.SLOTS_FILE
            EvolutionRunFolder.s_Write(path, json.dumps(slots).encode("utf-8"))
            return True
        except OSError:
            return False
        finally:
            pass

    def m_get_deadline(self) -> tuple[float, float, float]:
        """Return the moment the working queue will stop (0: never or no queue), and for a training
        time the seconds trained and wanted.
        """
        try:
            if not self.m_is_active():
                return 0.0, 0.0, 0.0
            state = Queue_Read(self.__m_store.m_root / self.STATE_FILE)
            end, done, wanted = (float(state.get(k, 0.0)) for k in ("deadline", "done", "wanted"))
            return end, done, wanted
        except (OSError, ValueError):
            return 0.0, 0.0, 0.0
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return True while a queue process is working."""
        try:
            state = Queue_Read(self.__m_store.m_root / self.STATE_FILE)
            return time.time() - float(state["updated"]) < self.ALIVE_SECONDS
        except (OSError, ValueError, KeyError):
            return False
        finally:
            pass

    @staticmethod
    def s_Deadline(until: str) -> float:
        """Return the limit for a TrainingClock, 0 for none.

        "10:45" is the moment the clock shows that next; "-1:30" is 90 minutes of training: -5400.
        """
        try:
            return Queue_Deadline(until)
        except ValueError as exc:
            raise ValueError(
                "Enter a time like 10:45, or a training time like -1:30"
            ) from exc
        finally:
            pass

    def m_run(self, slots: dict[str, int], until: str = "") -> int:
        """Queue process: round after round until a network is accepted, a stop or the deadline."""
        state, mine = self.__m_store.m_root / self.STATE_FILE, False
        try:
            self.__m_clock, self.__m_slots = TrainingClock(self.s_Deadline(until)), slots
            mine = Queue_Claim(state, self.ALIVE_SECONDS)
            if not mine:
                print("a queue is already working on these runs")
                return 1
            Queue_Keep_Awake()
            Queue_Measure_Earlier(self.__m_store, self.__m_measurer, state)
            troubles: list[float] = []
            while True:
                try:
                    if self.__m_step():
                        return 0
                except Exception as exc:  # such as a file in use: that must not end the night
                    now = time.time()
                    troubles = [then for then in troubles if now - then < self.TROUBLE_SPAN] + [now]
                    print(time.strftime("%H:%M:%S"), f"trouble, trying again: {exc}", flush=True)
                    if len(troubles) >= self.TROUBLES:
                        raise
                    time.sleep(5.0 * self.CHECK_SECONDS)
        except Exception as exc:
            print(f"queue failed: {exc}")
            return 1
        finally:
            if mine:
                EvolutionRunFolder.s_Delete(state)

    def __m_step(self) -> bool:
        """Look at everything once and start what is due; True when training ends here."""
        try:
            root, tried, seeder = self.__m_store.m_root, self.__m_tried, self.__m_seeder
            self.__m_close_ended()
            limit, changed = Queue_Take(root / self.UNTIL_FILE), Queue_Take(root / self.SLOTS_FILE)
            if limit is not None:
                self.__m_clock = TrainingClock(float(limit))
            if changed is not None:
                self.__m_slots = {kind: int(count) for kind, count in changed.items()}
            clock, slots, active = self.__m_clock, self.__m_slots, self.__m_active
            Queue_Beat(root / self.STATE_FILE, sorted(active), clock)
            if (root / self.STOP_FILE).is_file():  # a run may have started after the click
                return self.m_stop_all()
            rows = [row for _, group in self.__m_store.m_read_phases() for row in group]
            if not rows:
                raise RuntimeError("the plan cannot be read")
            if self.__m_measurer.m_update(rows):
                return False
            tried -= {r["folder"] for r in rows if r["state"] == "again"} - set(active)
            Queue_Update_Tried(rows, self.__m_seen, tried)
            Queue_Second_Chance(rows, set(active), tried, self.__m_repeated)
            self.__m_end_silent(rows)
            if self.__m_is_over(clock, rows, active, self.__m_ended):
                print(time.strftime("%H:%M:%S"), "time is up, every run saves and stops")
                self.m_stop_all(clock.m_get_reason())
                return True
            if clock.m_may_start() and self.__m_translator is None:
                self.__m_translator = self.__m_translate()
            ready = [  # a run that is starting still looks as if it was waiting
                row for row in rows if row["folder"] not in active
                and self.m_is_ready(row, rows, tried) and slots.get(row["spec"]["kind"], 0) > 0
            ]
            clock.m_tick(Queue_Is_Training(rows, ready, set(active), slots))
            ready = ready if clock.m_may_start() else []
            waits = self.__m_translator is not None
            if waits:  # HYBRID waits for the translated GRU, its base
                ready = [
                    row for row in ready
                    if row["spec"]["kind"] != "hybrid" or row["state"] != "waiting"
                ]
            if seeder.m_share(rows, self.__m_sent):
                print("a better network was sent into running NEAT runs", flush=True)
            idle = not ready and not active and not waits
            if idle and not Queue_Is_Blocked(rows, tried, self.OPEN_STATES):
                if not Queue_Next_Round(self.__m_store, rows, slots):
                    return True
                ready = []
            ready.sort(key=lambda row: row["state"] in ("stopped", "interrupted"))
            chosen = self.m_choose(ready, rows, set(active), slots)
            if chosen is not None:
                self.__m_begin(chosen)
            time.sleep(self.CHECK_SECONDS)
            return False
        except Exception:
            raise
        finally:
            pass

    def __m_begin(self, row: dict[str, Any]) -> bool:
        """Start a run; when that fails it is tried once more."""
        folder = row["folder"]
        try:
            self.__m_tried.add(folder)
            if row.get("repeated"):
                self.__m_repeated.add(folder)
            self.__m_active[folder] = self.m_start_run(row)
            return True
        except RuntimeError as exc:
            print(exc, flush=True)
            if folder not in self.__m_repeated:
                self.__m_repeated.add(folder)
                self.__m_tried.discard(folder)
            return False
        finally:
            pass

    def __m_close_ended(self) -> bool:
        """Forget processes that have ended; one that crashed no longer counts as training."""
        try:
            for folder in [name for name, run in self.__m_active.items() if run.poll() is not None]:
                del self.__m_active[folder]
                Queue_Close(Path(folder))
            if self.__m_translator is not None and self.__m_translator.poll() is not None:
                self.__m_translator = None
                Queue_Close(self.__m_translation)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_end_silent(self, rows: list[dict[str, Any]]) -> bool:
        """End own processes that hang: their runner would stay taken for ever."""
        try:
            working = dict(self.__m_active)
            looks = [
                (row["folder"], row["status"].get("updated"),
                 Queue_Patience(self.__m_store, row, self.HUNG_SECONDS))
                for row in rows if row["folder"] in working
            ]
            if self.__m_translator is not None:
                name = str(self.__m_translation)
                status = EvolutionRunFolder(self.__m_translation).m_read_status()
                looks.append((name, status.get("updated"), self.HUNG_SECONDS))
                working[name] = self.__m_translator
            for folder in Queue_Silent(looks, self.__m_signs):
                print(f"{folder} says nothing any more and is ended", flush=True)
                working[folder].kill()
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_is_over(
        self, clock: TrainingClock, rows: list[dict[str, Any]], active: dict[str, Any],
        ended: set[str],
    ) -> bool:
        """True when training ends now; a run that cannot be done in time is stopped before."""
        try:
            going = [row for row in rows if row["state"] in ("running", "paused")]
            if not clock.m_may_start() and not going and not active:
                return True
            for row in going:
                if row["folder"] not in ended and clock.m_is_too_long(row["seconds_left"]):
                    ended.add(row["folder"])
                    link = EvolutionRunFolder(Path(row["folder"]))
                    link.m_send_command(link.STOP, clock.m_get_reason())
            return clock.m_is_over(Queue_Pace(self.__m_store, going))
        except Exception:
            return clock.m_is_over(30.0)
        finally:
            pass

    def __m_translate(self) -> subprocess.Popen[bytes] | None:
        """Start translating the leading GRU for HYBRID, when that is needed."""
        try:
            leader = self.__m_seeder.m_needs_translation()
            if leader is None:
                return None
            folder = self.__m_seeder.m_translation(leader)
            folder.mkdir(parents=True, exist_ok=True)
            (folder / EvolutionRunStore.HISTORY_FILE).unlink(missing_ok=True)  # a stopped attempt
            root = self.__m_store.m_root
            TrainingRating.s_Load(root).m_save(folder)
            link, self.__m_translation = EvolutionRunFolder(folder), folder
            earlier = link.m_read_status()
            again = earlier.get("state") in ("running", "failed")
            attempts = int(earlier.get("attempts", 1)) + 1 if again else 1
            link.m_write_status(state="running", kind="hybrid", attempts=attempts)
            print(f"translating {leader['name']} for HYBRID", flush=True)
            command = [
                self.s_Python(), str(self.__m_repo / self.CLI), "translate", "--data",
                str(self.__m_data), "--run", str(folder), "--genome", leader["file"],
            ]
            with open(folder.with_suffix(".log"), "ab") as log:
                return Queue_Spawn(command, self.__m_repo, log)
        except Exception as exc:
            print(f"translation could not start: {exc}", flush=True)
            return None
        finally:
            pass

    def m_choose(
        self, ready: list[dict[str, Any]], rows: list[dict[str, Any]], active: set[str],
        slots: dict[str, int],
    ) -> dict[str, Any] | None:
        """Return the next run. The number of runners is a hard maximum for every method: idle
        runners never help another one.
        """
        try:
            for row in ready:
                kind = row["spec"]["kind"]
                busy = sum(
                    1 for other in rows if other["spec"].get("kind") == kind
                    and (other["state"] in ("running", "paused") or other["folder"] in active)
                )
                if busy < slots.get(kind, 0):
                    return row
            return None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_Slots(text: str) -> dict[str, int]:
        """Read "neat=2,gru=2,hybrid=2"."""
        try:
            pairs = (part.split("=") for part in text.split(",") if part)
            return {kind.strip(): max(0, int(count)) for kind, count in pairs}
        except ValueError as exc:
            raise ValueError("Runners must look like neat=2,gru=2,hybrid=2") from exc
        finally:
            pass

    def m_is_ready(
        self, row: dict[str, Any], rows: list[dict[str, Any]], tried: set[str]
    ) -> bool:
        """True for an open run whose source run (for HYBRID) has finished."""
        try:
            if row["state"] not in self.OPEN_STATES or row["folder"] in tried:
                return False
            if "kind" not in row["spec"]:
                return False
            if row["spec"]["kind"] == "hybrid" and self.__m_seeder.m_find("evolved") is not None:
                return True  # it can start from the best network so far
            source = row["spec"].get("source")
            if source is None:
                return True
            folder = self.__m_store.m_folder({"name": source})
            if not (folder / EvolutionRunFolder.FRONT_RUNNER).is_file():
                return False
            origin = next((r for r in rows if r["folder"] == str(folder)), None)
            closed = origin is None or "kind" not in origin["spec"]  # an earlier round
            return closed or (origin is not None and origin["state"] == "finished")
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Python() -> str:
        """Return the console Python of this environment (the window may run in pythonw)."""
        try:
            return sys.executable.replace("pythonw", "python")
        except Exception:
            return "python"
        finally:
            pass
