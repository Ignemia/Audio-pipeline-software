"""Finish time and following rounds, scoped to TrainingRunQueue."""

import ctypes
import json
import os
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.hybrid_trainer import HybridTrainer
from tools.vad_training.quiet_window import QuietWindow
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.run_measurer import RunMeasurer
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.training_clock import TrainingClock
from tools.vad_training.training_rating import TrainingRating

SETTLE_SECONDS: float = 0.5
LONGEST_LOOK: float = 60.0  # a longer pause between two looks: the computer slept


def Queue_Next_Round(
    store: EvolutionRunStore, rows: list[dict[str, Any]], slots: dict[str, int]
) -> bool:
    """Plan the next round once nothing of this one is left; False when training ends here: with
    an accepted network, or when no run finished, because a new round would fail as well.
    """
    try:
        kinds = {kind for kind, count in slots.items() if count > 0}
        if not kinds:
            return False
        if any(row["state"] in ("running", "paused") for row in rows):
            return True  # started by hand: wait for it
        if not any(r["state"] == "finished" and r["spec"].get("kind") in kinds for r in rows):
            print("no run of this round finished, so no new round starts", flush=True)
            return False
        rule = TrainingRating.s_Load(store.m_root)
        good = [row["name"] for row in rows if row["facts"] and not TeacherRating.s_Is(row["spec"])
                and not rule.m_problems(row["facts"])]
        if good:
            print(f"accepted: {', '.join(good)}; no new round starts", flush=True)
            return False
        print(f"round {store.m_new_round()} starts, nothing is accepted yet", flush=True)
        return True
    except OSError as exc:
        return AppLog.s_Expected(
            exc, True)  # the window is reading the plan at this moment: try again
    finally:
        pass


def Queue_Deadline(until: str) -> float:
    """Return the moment meant by "10:45", minus the seconds of "-1:30", 0 for an empty text."""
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
            return -left.total_seconds()
        clock = datetime.strptime(text, "%H:%M")
        moment = now.replace(hour=clock.hour, minute=clock.minute, second=0, microsecond=0)
        return (moment if moment > now else moment + timedelta(days=1)).timestamp()
    except ValueError:
        raise
    finally:
        pass


def Queue_Take(path: Path) -> Any:
    """Return what the window left for the queue in a file and remove it; None without one."""
    try:
        if not path.is_file():
            return None
        value = json.loads(path.read_text(encoding="utf-8"))
        path.unlink(missing_ok=True)
        return value
    except (OSError, ValueError) as exc:
        return AppLog.s_Expected(exc, None)
    finally:
        pass


def Queue_Pace(store: EvolutionRunStore, rows: list[dict[str, Any]]) -> float:
    """Return the seconds of the slowest latest generation of the NEAT runs under way."""
    try:
        pace = 0.0
        for row in rows:
            if row["state"] == "running" and row["spec"].get("kind", "neat") == "neat":
                last = store.m_read_history(Path(row["folder"]))[-1:]
                pace = max([pace] + [float(record.get("seconds", 0.0)) for record in last])
        return pace
    except Exception as exc:
        return AppLog.s_Handled(exc, 30.0)
    finally:
        pass


def Queue_Is_Training(
    rows: list[dict[str, Any]], ready: list[dict[str, Any]], active: set[str],
    slots: dict[str, int],
) -> bool:
    """True while every runner that has something to do is at work.

    False while a run is starting and while a runner is free although a run could take it: at the
    start of a round, or when HYBRID waits for its translated GRU.
    """
    try:
        if not any(row["state"] == "running" for row in rows):
            return False
        waits = {row["folder"] for row in ready}
        still = ("waiting", "again", "stopped", "interrupted")
        if any(row["folder"] in active and row["state"] in still for row in rows):
            return False
        for kind, count in slots.items():
            mine = [row for row in rows if row["spec"].get("kind") == kind]
            busy = sum(row["state"] in ("running", "paused") for row in mine)
            if busy < count and any(row["folder"] in waits for row in mine):
                return False
        return True
    except Exception as exc:
        return AppLog.s_Handled(exc, True)
    finally:
        pass


def Queue_Read(path: Path) -> dict[str, Any]:
    """Return what the queue last said about itself; empty without a queue."""
    try:
        return dict(json.loads(EvolutionRunFolder.s_Read(path)))
    except (OSError, ValueError) as exc:
        return AppLog.s_Expected(exc, {})
    finally:
        pass


def Queue_Beat(
    path: Path, active: list[str] | None = None, clock: TrainingClock | None = None
) -> bool:
    """Tell the window that the queue is alive; without a clock: that it is about to start."""
    try:
        state: dict[str, Any] = {"updated": time.time(), "pid": 0, "active": active or []}
        if clock is not None:
            state.update(pid=os.getpid(), deadline=clock.m_get_end(),
                         done=clock.m_get_trained(), wanted=clock.m_get_wanted())
        EvolutionRunFolder.s_Write(path, json.dumps(state).encode("utf-8"))
        return True
    except OSError as exc:
        return AppLog.s_Expected(exc, False)
    finally:
        pass


def Queue_Claim(path: Path, alive_seconds: float) -> bool:
    """Make this process the only queue; False when another one is at work.

    Two that start together both write, and only the one whose number stays goes on.
    """
    try:
        state = Queue_Read(path)
        fresh = time.time() - float(state.get("updated", 0.0)) < alive_seconds
        if fresh and state.get("pid"):
            return False
        Queue_Beat(path, [], TrainingClock(0.0))
        time.sleep(SETTLE_SECONDS)
        return Queue_Read(path).get("pid") == os.getpid()
    except (OSError, TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, False)
    finally:
        pass


def Queue_Keep_Awake() -> bool:
    """Ask Windows not to sleep while this process works; the screen may still switch off."""
    try:
        system = getattr(ctypes, "windll", None)
        if system is None:
            return False
        continuous, needed = 0x80000000, 0x00000001
        return bool(system.kernel32.SetThreadExecutionState(continuous | needed))
    except Exception as exc:
        return AppLog.s_Handled(exc, False)
    finally:
        pass


def Queue_Close(folder: Path) -> bool:
    """Mark a run whose process has ended but that still says it trains; True when it did."""
    try:
        link = EvolutionRunFolder(folder)
        if link.m_read_status().get("state") not in ("running", "paused"):
            return False
        return link.m_write_status(state="failed")
    except Exception as exc:
        return AppLog.s_Handled(exc, False)
    finally:
        pass


def Queue_Set_Aside(folder: Path, networks: bool) -> int:
    """Rename what an earlier attempt left behind, so a run can start afresh; returns how many."""
    try:
        names = [EvolutionRunStore.HISTORY_FILE]
        names += [EvolutionRunStore.MODEL_FILES[0], EvolutionRunFolder.FRONT_RUNNER]
        count = 0
        for name in names if networks else names[:1]:
            path = folder / name
            if path.is_file():
                EvolutionRunFolder.s_Swap(path, path.with_suffix(".old"))
                count += 1
        return count
    except OSError:
        raise
    finally:
        pass


def Queue_Is_Fresh(row: dict[str, Any]) -> bool:
    """True for a run that starts from the beginning: a new one, or one with nothing to go on."""
    try:
        folder, method = Path(row["folder"]), row["spec"].get("kind", "neat")
        if row["state"] == "waiting" or method == "gru":
            return True
        if method == "hybrid":  # it continues from its last whole generation
            return row["state"] == "again" or not (folder / HybridTrainer.POPULATION).is_file()
        return not EvolutionRunFolder(folder).m_find_checkpoint()
    except Exception:
        raise
    finally:
        pass


def Queue_Second_Chance(
    rows: list[dict[str, Any]], active: set[str], tried: set[str], repeated: set[str]
) -> int:
    """Let every run that crashed start once more; returns how many are waiting for that.

    A run stopped by hand is not among them.
    """
    try:
        count = 0
        for row in rows:
            folder = row["folder"]
            if row["state"] not in ("failed", "interrupted") or row["at"] == "unreadable":
                continue
            if folder in active or folder in repeated or "kind" not in row["spec"]:
                continue
            row.update(state="interrupted", repeated=True)
            tried.discard(folder)
            count += 1
        return count
    except Exception:
        raise
    finally:
        pass


def Queue_Silent(
    looks: list[tuple[str, Any, float]], signs: dict[str, tuple[Any, float, float]]
) -> list[str]:
    """Return the runs that have said nothing for longer than they may.

    A look is (run, its last sign of life, patience in seconds). signs is kept between two calls:
    (last sign, silent seconds, when that was seen). Time in which the computer slept is left out.
    """
    try:
        now, silent = time.time(), []
        for gone in set(signs) - {name for name, _, _ in looks}:
            del signs[gone]
        for name, sign, patience in looks:
            known, quiet, seen = signs.get(name, (None, 0.0, now))
            if name not in signs or known != sign:
                signs[name] = (sign, 0.0, now)
                continue
            quiet += min(LONGEST_LOOK, max(0.0, now - seen))
            signs[name] = (sign, quiet, now)
            if quiet > patience:
                silent.append(name)
        return silent
    except Exception:
        raise
    finally:
        pass


def Queue_Is_Blocked(rows: list[dict[str, Any]], tried: set[str], states: tuple[str, ...]) -> bool:
    """True while a run under way may still unlock another one, or be followed by one."""
    try:
        waiting = any(
            row["state"] in states and "kind" in row["spec"]
            and (row["spec"].get("source") or row["folder"] in tried) for row in rows
        )
        return waiting and any(row["state"] in ("running", "paused") for row in rows)
    except Exception as exc:
        return AppLog.s_Handled(exc, False)
    finally:
        pass


def Queue_Update_Tried(
    rows: list[dict[str, Any]], seen: dict[str, str], tried: set[str]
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
    except Exception as exc:
        return AppLog.s_Handled(exc, False)
    finally:
        pass


def Queue_Arguments(store: EvolutionRunStore, data: Path, row: dict[str, Any]) -> list[str]:
    """Return the command line of a run, after the program."""
    try:
        spec, folder = row["spec"], Path(row["folder"])
        kind = spec.get("kind", "neat")
        if kind == "gru":  # what all of them have together
            row = {**row, "seconds_left": 60.0 * RoundClock(store).m_get()[RoundClock.GRU]}
        elif row["state"] == "again":
            row = {**row, "seconds_left": 60.0 * float(spec.get("minutes", 20))}
        minutes = max(0.2, float(row["seconds_left"]) / 60.0)  # the run's settings come first
        command = [
            "evolve" if kind == "neat" else "gradient", "--data", str(data), "--run", str(folder),
            "--seed", str(spec.get("seed", 0)), "--minutes", f"{minutes:.2f}",
        ]
        if kind == "neat":
            checkpoint = EvolutionRunFolder(folder).m_find_checkpoint()
            return command + (["--checkpoint", checkpoint] if checkpoint else [])
        command += ["--kind", kind]
        if kind == "gru":
            command += ["--runners", str(row.get("runners", 1)), "--device", spec.get("device", "")]
            family = [str(Path(member["folder"])) for member in row.get("family", ())]
            return command + (["--family", *family] if family else [])
        if kind == "hybrid":
            source = store.m_folder({"name": spec["source"]})
            genome = source / EvolutionRunFolder.FRONT_RUNNER
            command += ["--genome", str(genome)] if genome.is_file() else []
        return command
    except Exception:
        raise
    finally:
        pass


def Queue_Family(
    row: dict[str, Any], ready: list[dict[str, Any]], slots: dict[str, int]
) -> dict[str, Any]:
    """Return a GRU run with all others that can start now: they train in one process.

    The number of runners says how many of them train at a time. One for the processor is alone.
    """
    try:
        def Joins(other: dict[str, Any]) -> bool:
            """True for a GRU that trains on the graphics card."""
            return other["spec"].get("kind") == "gru" and not other["spec"].get("device")

        if not Joins(row):
            return row
        family = [other for other in ready if other is not row and Joins(other)]
        return {**row, "family": family, "runners": max(1, slots.get("gru", 1))}
    except Exception:
        raise
    finally:
        pass


def Queue_Tell_Runners(active: dict[str, Any], count: int) -> int:
    """Tell GRUs that train together how many may do so at a time; returns how many were told."""
    try:
        told = 0
        for folder in active:
            if Path(folder).name.startswith("gru"):
                told += EvolutionRunFolder(Path(folder)).m_send_command("runners", count)
        return told
    except Exception:
        raise
    finally:
        pass


def Queue_Has_Room(
    governor: GpuGovernor, row: dict[str, Any], active: dict[str, Any],
    values: dict[str, float] | None = None,
) -> bool:
    """True when the card has memory for one more run, which is kept for it; the only one may."""
    try:
        kind = row["spec"].get("kind", "")
        known = (values or RoundClock.STANDARD).get(f"needs_{kind}", 0.0)
        needed = 0.0 if row["spec"].get("device") else known
        free = not active or governor.m_has_room(needed)
        governor.m_promise(needed if free else 0.0)
        return free
    except Exception:
        raise
    finally:
        pass


def Queue_Translate(
    store: EvolutionRunStore, seeder: ChampionSeeder, command: list[str]
) -> tuple[subprocess.Popen[bytes] | None, Path]:
    """Start translating the leading GRU, when that is needed; returns process and folder."""
    try:
        leader = seeder.m_needs_translation()
        if leader is None:
            return None, Path()
        folder = seeder.m_translation(leader)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / EvolutionRunStore.HISTORY_FILE).unlink(missing_ok=True)  # a stopped attempt
        TrainingRating.s_Load(store.m_root).m_save(folder)
        link = EvolutionRunFolder(folder)
        earlier = link.m_read_status()
        again = earlier.get("state") in ("running", "failed")
        attempts = int(earlier.get("attempts", 1)) + 1 if again else 1
        link.m_write_status(state="running", kind="hybrid", attempts=attempts)
        print(f"translating {leader['name']} for HYBRID", flush=True)
        whole = [*command, "--run", str(folder), "--genome", leader["file"]]
        with open(folder.with_suffix(".log"), "ab") as log:
            return Queue_Spawn(whole, Path(__file__).resolve().parents[3], log), folder
    except Exception:
        raise
    finally:
        pass


def Queue_Spawn(command: list[str], folder: Path, log: Any) -> subprocess.Popen[bytes]:
    """Start a process without a console window."""
    try:
        settings = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
        started = subprocess.Popen(
            command, cwd=str(folder), stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            env=settings, creationflags=QuietWindow.BACKGROUND)
        AppLog.s_Info("process started", pid=started.pid, command=command)
        return started
    except Exception:
        raise
    finally:
        pass


def Queue_Patience(store: EvolutionRunStore, row: dict[str, Any], least: float) -> float:
    """Return after how many silent seconds a run hangs; slow generations get more."""
    try:
        last = store.m_read_history(Path(row["folder"]))[-1:]
        if not last:
            return 3.0 * least
        return max(least, 10.0 * float(last[0].get("seconds", 0.0)))
    except Exception as exc:
        return AppLog.s_Handled(exc, 3.0 * least)
    finally:
        pass


def Queue_Measure_Earlier(
    store: EvolutionRunStore, measurer: RunMeasurer, beat: Path
) -> int:
    """Complete the measurements of earlier rounds and translations, which may lead."""
    try:
        rows = [row for _, group in store.m_read_rounds()[1:] for row in group]
        for folder in (store.m_root / ChampionSeeder.FOLDER).glob("*/"):
            rows.append(store.m_read_run({"name": folder.name, "folder": str(folder)}))
        count = 0
        for row in rows:
            if measurer.m_update([row]):
                count += 1
                Queue_Beat(beat, [], TrainingClock(0.0))
        return count
    except Exception as exc:
        AppLog.s_Failed(exc, "earlier networks were not measured again")
        return 0
    finally:
        pass
