"""Finish time and following rounds, scoped to TrainingRunQueue."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.training_rating import TrainingRating


def Queue_Next_Round(
    store: EvolutionRunStore, rows: list[dict[str, Any]], slots: dict[str, int]
) -> bool:
    """Plan the next round once nothing of this one is left; False when training ends here.

    It ends with an accepted network, or when no run finished: a new round would fail as well.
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
        good = [row["name"] for row in rows if row["facts"] and not rule.m_problems(row["facts"])]
        if good:
            print(f"accepted: {', '.join(good)}; no new round starts", flush=True)
            return False
        print(f"round {store.m_new_round()} starts, nothing is accepted yet", flush=True)
        return True
    except OSError:
        return True  # the window is reading the plan at this moment: try again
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
    except (OSError, ValueError):
        return None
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
    except Exception:
        return 30.0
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
    except Exception:
        return True
    finally:
        pass
