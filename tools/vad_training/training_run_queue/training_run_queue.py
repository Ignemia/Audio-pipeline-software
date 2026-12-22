"""Starts and resumes training runs as their own processes, a few at a time."""

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.hybrid_trainer import HybridTrainer
from tools.vad_training.run_measurer import RunMeasurer
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class TrainingRunQueue:
    """Works through the plan. Runs are separate processes, so the window may be closed."""

    STATE_FILE: str = "queue.json"
    STOP_FILE: str = "queue.stop"
    UNTIL_FILE: str = "queue.until"
    SLOTS_FILE: str = "queue.slots"
    CLI: str = "tools/vad_training/formant_training_cli/__init__.py"
    CHECK_SECONDS: float = 2.0
    SAVE_SECONDS: float = 12.0
    OPEN_STATES: tuple[str, ...] = ("waiting", "stopped", "interrupted", "again")

    def __init__(self, store: EvolutionRunStore, data_dir: Path) -> None:
        """Bind the runs and the folder with the training data."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_data: Path = Path(data_dir).resolve()
            self.__m_repo: Path = Path(__file__).resolve().parents[3]
            self.__m_seeder: ChampionSeeder = ChampionSeeder(store)
        except Exception as exc:
            raise RuntimeError("Failed to initialize TrainingRunQueue") from exc
        finally:
            pass

    def m_command(self, row: dict[str, Any]) -> list[str]:
        """Return the command that starts a run, or resumes it from its newest checkpoint."""
        try:
            spec, folder = row["spec"], Path(row["folder"])
            kind = spec.get("kind", "neat")
            if row["state"] == "again":
                row = {**row, "seconds_left": 60.0 * float(spec.get("minutes", 20))}
            minutes = max(0.2, float(row["seconds_left"]) / 60.0)  # the run's settings come first
            command = [
                self.s_Python(), str(self.__m_repo / self.CLI),
                "evolve" if kind == "neat" else "gradient",
                "--data", str(self.__m_data), "--run", str(folder),
                "--seed", str(spec.get("seed", 0)), "--minutes", f"{minutes:.2f}",
            ]
            if kind == "neat":
                checkpoint = EvolutionRunFolder(folder).m_find_checkpoint()
                return command + (["--checkpoint", checkpoint] if checkpoint else [])
            command += ["--kind", kind]
            if kind == "hybrid":
                source = self.__m_store.m_folder({"name": spec["source"]})
                genome = source / EvolutionRunFolder.FRONT_RUNNER
                command += ["--genome", str(genome)] if genome.is_file() else []
            return command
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
            if fresh and method != "neat":
                saved.unlink(missing_ok=True)
                history = folder / EvolutionRunStore.HISTORY_FILE
                if history.is_file():
                    history.replace(history.with_suffix(".old"))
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
            with open(folder.with_suffix(".log"), "ab") as log:
                return self.__m_spawn(self.m_command(row), log)
        except Exception as exc:
            raise RuntimeError(f"Could not start {row.get('name')}: {exc}") from exc
        finally:
            pass

    def m_start_queue(self, slots: dict[str, int], until: str = "") -> bool:
        """Window: start a background process that works through everything still open."""
        try:
            for name in (self.STOP_FILE, self.UNTIL_FILE, self.SLOTS_FILE):
                (self.__m_store.m_root / name).unlink(missing_ok=True)
            command = [
                self.s_Python(), str(self.__m_repo / self.CLI), "queue",
                "--data", str(self.__m_data), "--run", str(self.__m_store.m_root.resolve()),
                "--slots", ",".join(f"{kind}={count}" for kind, count in slots.items()),
                f"--until={until}",
            ]
            with open(self.__m_store.m_root / "queue.log", "ab") as log:
                self.__m_spawn(command, log)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop_all(self) -> bool:
        """Window: end the queue and let every active run save and stop."""
        try:
            (self.__m_store.m_root / self.STOP_FILE).write_text("stop", encoding="utf-8")
            for _, rows in self.__m_store.m_read_phases():
                for row in rows:
                    if row["state"] in ("running", "paused"):
                        link = EvolutionRunFolder(Path(row["folder"]))
                        link.m_send_command(link.STOP)
            for folder in (self.__m_store.m_root / ChampionSeeder.FOLDER).glob("*/"):
                link = EvolutionRunFolder(folder)
                if link.m_read_status().get("state") == "running":
                    link.m_send_command(link.STOP)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_change_deadline(self, until: str) -> float:
        """Window: give the working queue another finish time; returns it (0: no limit)."""
        try:
            deadline = self.s_Deadline(until)
            path = self.__m_store.m_root / self.UNTIL_FILE
            path.write_text(str(deadline), encoding="utf-8")
            return deadline
        except ValueError:
            raise
        finally:
            pass

    def m_change_slots(self, slots: dict[str, int]) -> bool:
        """Window: give the working queue other numbers of runners."""
        try:
            path = self.__m_store.m_root / self.SLOTS_FILE
            path.write_text(json.dumps(slots), encoding="utf-8")
            return True
        except OSError:
            return False
        finally:
            pass

    def __m_new_slots(self, root: Path, slots: dict[str, int]) -> dict[str, int]:
        """Queue process: take over changed numbers of runners."""
        try:
            path = root / self.SLOTS_FILE
            if not path.is_file():
                return slots
            changed = {str(k): int(v) for k, v in json.loads(path.read_text("utf-8")).items()}
            path.unlink(missing_ok=True)
            return changed
        except (OSError, ValueError, AttributeError):
            return slots
        finally:
            pass

    def m_update_tried(
        self, rows: list[dict[str, Any]], seen: dict[str, str], tried: set[str]
    ) -> bool:
        """Decide which unfinished runs may start again.

        A run stopped by hand rests; as soon as another run of its method finishes, the unfinished
        ones of that method take part again, until all of them are finished.
        """
        try:
            for row in rows:
                before, now = seen.get(row["folder"]), row["state"]
                seen[row["folder"]] = now
                if before in ("running", "paused") and now in ("stopped", "interrupted"):
                    tried.add(row["folder"])
            for row in rows:
                if row["state"] == "finished" and row["folder"] + "|done" not in seen:
                    seen[row["folder"] + "|done"] = "finished"
                    kind = row["spec"].get("kind")
                    tried -= {r["folder"] for r in rows if r["spec"].get("kind") == kind}
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_new_deadline(self, root: Path, deadline: float) -> float:
        """Queue process: take over a changed finish time."""
        try:
            path = root / self.UNTIL_FILE
            if not path.is_file():
                return deadline
            changed = float(path.read_text(encoding="utf-8"))
            path.unlink(missing_ok=True)
            return changed
        except (OSError, ValueError):
            return deadline
        finally:
            pass

    def m_get_deadline(self) -> float:
        """Return when the working queue stops everything, 0 for never or no queue."""
        try:
            if not self.m_is_active():
                return 0.0
            path = self.__m_store.m_root / self.STATE_FILE
            return float(json.loads(path.read_text(encoding="utf-8")).get("deadline", 0.0))
        except (OSError, ValueError):
            return 0.0
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return True while a queue process is working."""
        try:
            path = self.__m_store.m_root / self.STATE_FILE
            state = json.loads(path.read_text(encoding="utf-8"))
            return time.time() - float(state["updated"]) < 10.0 * self.CHECK_SECONDS
        except (OSError, ValueError, KeyError):
            return False
        finally:
            pass

    @staticmethod
    def s_Deadline(until: str) -> float:
        """Return the moment to stop, 0 for no limit.

        "10:45" is the next time the clock shows that; "-1:30" is 90 minutes from now.
        """
        try:
            text = until.strip().replace("\u2212", "-").replace("\u2013", "-")
            if not text:
                return 0.0
            now = datetime.now()
            if text.startswith("-"):
                hours, minutes = text[1:].split(":")
                if not (hours.isdigit() and minutes.isdigit() and int(minutes) < 60):
                    raise ValueError(text)
                left = timedelta(hours=int(hours), minutes=int(minutes))
                if not left:
                    raise ValueError(text)
                return (now + left).timestamp()
            clock = datetime.strptime(text, "%H:%M")
            moment = now.replace(hour=clock.hour, minute=clock.minute, second=0, microsecond=0)
            return (moment if moment > now else moment + timedelta(days=1)).timestamp()
        except ValueError as exc:
            raise ValueError(
                "Enter a time like 10:45, or a training time like -1:30"
            ) from exc
        finally:
            pass

    def __m_is_late(self, deadline: float, rows: list[dict[str, Any]]) -> bool:
        """True when the slowest run needs the remaining time to finish what it is doing."""
        try:
            if not deadline:
                return False
            pace = 0.0
            for row in rows:
                if row["state"] == "running" and row["spec"].get("kind", "neat") == "neat":
                    last = self.__m_store.m_read_history(Path(row["folder"]))[-1:]
                    pace = max([pace] + [float(record.get("seconds", 0.0)) for record in last])
            return time.time() > deadline - self.SAVE_SECONDS - 2.0 * pace
        except Exception:
            return time.time() > deadline - 60.0
        finally:
            pass

    def m_run(self, slots: dict[str, int], until: str = "") -> int:
        """Queue process: start open runs until none is left, the stop file or the deadline."""
        root = self.__m_store.m_root
        try:
            deadline = self.s_Deadline(until)
            if self.m_is_active():
                print("a queue is already working on these runs")
                return 1
            active: dict[str, subprocess.Popen[bytes]] = {}
            tried: set[str] = set()
            sent: set[tuple[str, str]] = set()
            seen: dict[str, str] = {}
            translator: subprocess.Popen[bytes] | None = None
            measurer = RunMeasurer(self.__m_data / "features")
            self.__m_measure_earlier(measurer)
            while True:
                active = {name: run for name, run in active.items() if run.poll() is None}
                deadline = self.__m_new_deadline(root, deadline)
                slots = self.__m_new_slots(root, slots)
                self.__m_beat(root, active, deadline)
                if (root / self.STOP_FILE).is_file():
                    return 0
                rows = [row for _, group in self.__m_store.m_read_phases() for row in group]
                if measurer.m_update(rows):
                    continue
                tried -= {r["folder"] for r in rows if r["state"] == "again"} - set(active)
                self.m_update_tried(rows, seen, tried)
                if self.__m_is_late(deadline, rows):
                    print(time.strftime("%H:%M:%S"), "time is up, every run saves and stops")
                    self.m_stop_all()
                    return 0
                if translator is None or translator.poll() is not None:
                    translator = self.__m_translate()
                ready = [
                    row for row in rows
                    if self.m_is_ready(row, rows, tried) and slots.get(row["spec"]["kind"], 0) > 0
                ]
                if translator is not None:  # NEAT and HYBRID wait for the translated champion
                    self.__m_seeder.m_share(rows, sent)
                    ready = [
                        row for row in ready
                        if row["spec"]["kind"] == "gru" or row["state"] != "waiting"
                    ]
                    if not ready:
                        time.sleep(self.CHECK_SECONDS)
                        continue
                if self.__m_seeder.m_share(rows, sent):
                    print("a better network was sent into running NEAT runs", flush=True)
                if not ready and not active and not self.__m_is_blocked(rows, tried):
                    return 0
                ready.sort(key=lambda row: row["state"] in ("stopped", "interrupted"))
                chosen = self.m_choose(ready, rows, set(active), slots)
                if chosen is not None:
                    tried.add(chosen["folder"])
                    active[chosen["folder"]] = self.m_start_run(chosen)
                time.sleep(self.CHECK_SECONDS)
        except Exception as exc:
            print(f"queue failed: {exc}")
            return 1
        finally:
            (root / self.STATE_FILE).unlink(missing_ok=True)

    def __m_measure_earlier(self, measurer: RunMeasurer) -> int:
        """Complete the measurements of earlier rounds and translations, which may lead."""
        try:
            rows = [row for _, group in self.__m_store.m_read_rounds()[1:] for row in group]
            for folder in (self.__m_store.m_root / ChampionSeeder.FOLDER).glob("*/"):
                rows.append(self.__m_store.m_read_run({"name": folder.name, "folder": str(folder)}))
            return measurer.m_update(rows)
        except Exception as exc:
            print(f"earlier networks were not measured again: {exc}", flush=True)
            return 0
        finally:
            pass

    def __m_translate(self) -> subprocess.Popen[bytes] | None:
        """Start translating the leading GRU for NEAT and HYBRID, when that is needed."""
        try:
            leader = self.__m_seeder.m_needs_translation()
            if leader is None:
                return None
            folder = self.__m_seeder.m_translation(leader)
            folder.mkdir(parents=True, exist_ok=True)
            root = self.__m_store.m_root
            TrainingRating.s_Load(root).m_save(folder)
            EvolutionRunFolder(folder).m_write_status(state="running", kind="hybrid")
            print(f"translating {leader['name']} for NEAT and HYBRID", flush=True)
            command = [
                self.s_Python(), str(self.__m_repo / self.CLI), "translate", "--data",
                str(self.__m_data), "--run", str(folder), "--genome", leader["file"],
            ]
            with open(folder.with_suffix(".log"), "ab") as log:
                return self.__m_spawn(command, log)
        except Exception as exc:
            print(f"translation could not start: {exc}", flush=True)
            return None
        finally:
            pass

    def m_choose(
        self, ready: list[dict[str, Any]], rows: list[dict[str, Any]], active: set[str],
        slots: dict[str, int],
    ) -> dict[str, Any] | None:
        """Return the next run. Each method gets its own runners first; a runner whose method has
        nothing left to do helps out elsewhere, so the total is always used. A method set to 0
        stays at 0.
        """
        try:
            live = {
                row["folder"] for row in rows
                if "kind" in row["spec"] and row["state"] in ("running", "paused")
            }
            idle = sum(slots.values()) - len(live | active)
            if idle <= 0:
                return None
            for row in ready:
                kind = row["spec"]["kind"]
                busy = sum(
                    1 for other in rows if other["spec"].get("kind") == kind
                    and (other["state"] in ("running", "paused") or other["folder"] in active)
                )
                if busy < slots.get(kind, 0):
                    return row
            wanted = (row for row in ready if slots.get(row["spec"]["kind"], 0) > 0)
            return next(wanted, None)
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

    def __m_is_blocked(self, rows: list[dict[str, Any]], tried: set[str]) -> bool:
        """True while a run under way may still unlock another one, or be followed by one."""
        try:
            waiting = any(
                row["state"] in self.OPEN_STATES and "kind" in row["spec"]
                and (row["spec"].get("source") or row["folder"] in tried) for row in rows
            )
            return waiting and any(row["state"] in ("running", "paused") for row in rows)
        except Exception:
            return False
        finally:
            pass

    def __m_beat(self, root: Path, active: dict[str, Any], deadline: float) -> bool:
        """Tell the window that the queue is alive."""
        try:
            state = {"updated": time.time(), "pid": os.getpid(), "active": sorted(active),
                     "deadline": deadline}
            (root / self.STATE_FILE).write_text(json.dumps(state), encoding="utf-8")
            return True
        except OSError:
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

    def __m_spawn(self, command: list[str], log: Any) -> subprocess.Popen[bytes]:
        """Start a process without a console window."""
        try:
            settings = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
            return subprocess.Popen(
                command, cwd=str(self.__m_repo), stdin=subprocess.DEVNULL, stdout=log,
                stderr=log, env=settings,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            raise
        finally:
            pass
