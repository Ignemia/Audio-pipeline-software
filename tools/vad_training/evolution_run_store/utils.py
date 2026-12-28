"""What the window says about a run: where it is, its network's size and why it ended."""

import json
import math
import time
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K

SILENT_SECONDS: float = 120.0


def Run_Network_Size(model: dict[str, Any]) -> dict[str, int] | None:
    """Return the hidden neurons and connections of a stored network; None without one.

    A GRU unit has three sets of links (two gates and the unit itself); all of them count.
    """
    try:
        if not model:
            return None
        inputs, outputs = int(model["inputs"]), int(model["outputs"])
        if model.get("units"):
            depth, units = (int(value) for value in model["units"])
            widths = [int(width) for width in model.get("widths") or depth * [units]]
            feeds = [inputs, *widths[:-1]]
            sizes = zip(feeds, widths, strict=True)
            links = sum(3 * width * (feed + width) for feed, width in sizes)
            return {"neurons": sum(widths),
                    "links": links + widths[-1] * int(model.get("read", outputs))}
        return {"neurons": len(model["layers"]) - outputs, "links": len(model["links"])}
    except (KeyError, TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, None)
    finally:
        pass


def Run_Old_Steps(path: Path) -> int | None:
    """Return the steps of a GRU run started before there were generations; None for others.

    path is the run's own settings file; 0 means that run had no number of steps.
    """
    try:
        stored = json.loads(path.read_text(encoding="utf-8")).get("gru")
        if not stored or "generations" in stored:
            return None
        return int(stored.get("steps", 0))
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        return AppLog.s_Expected(exc, None)
    finally:
        pass


def Run_Gru_At(row: dict[str, Any], last: dict[str, Any], per: int, total: int) -> str:
    """Return where a GRU run stands: its generation and the step inside it.

    last is the newest history line, per the steps of one generation, total the generations.
    """
    try:
        status = row["status"]
        number = int(status.get("generation") or last.get("generation") or 1)
        text = f"Generation {number} of {int(status.get('generations') or total)}"
        if status.get("waiting") and row["state"] in ("running", "paused"):
            return f"{text}, waiting for the others"
        step = min(per, max(0, row["done"] - (number - 1) * per))
        return f"{text}, step {step:,} of {per:,}"
    except (KeyError, TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, str(row.get("at", "")))
    finally:
        pass


def Run_Since(status: dict[str, Any], now: float) -> float:
    """Return the seconds that a training went on since it last told how long it trained.

    A NEAT run tells that once per generation, which may take many minutes; in between it tells
    how many batches are tested. After its last sign of life at most two minutes count: then
    nobody knows whether it still trains.
    """
    try:
        updated = float(status.get("updated") or 0.0)
        silent = min(SILENT_SECONDS, max(0.0, now - updated))
        if status.get("counted_at"):
            return max(0.0, updated - float(status["counted_at"])) + silent
        done = int(status.get("tested") or 0)  # it began before it told the moment
        whole = done >= int(status.get("batches") or 0) - 1  # maybe of the generation before
        return silent + (0.0 if whole else done * float(status.get("batch_seconds") or 0.0))
    except (TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, 0.0)
    finally:
        pass


def Run_Seconds_Left(row: dict[str, Any], pace: float = 0.0, now: float = 0.0) -> float | None:
    """Return the seconds until a running or paused training ends; None when it has no limit.

    It tells its own limit in its status, a GRU the time that all of them have left together.
    pace is how long its last generation took. A NEAT run ends only after a complete generation,
    so what is left of the last one counts too. now 0 reads the clock.
    """
    try:
        status = row["status"]
        limit = float(status.get("budget_seconds") or 0.0)
        shared = status.get("left_seconds")
        if row["state"] not in ("running", "paused") or (limit <= 0.0 and shared is None):
            return None
        if shared is None and limit >= 60.0 * K.NO_LIMIT_MINUTES:
            return None
        left = limit - float(status.get("trained_seconds") or 0.0)
        left = left if shared is None else float(shared)
        since = 0.0
        if row["state"] == "running" and not status.get("waiting"):
            since = Run_Since(status, now or time.time())
        if shared is None and status.get("kind") in ("neat", "guided"):
            tested = int(status.get("batches") or 0) * float(status.get("batch_seconds") or 0.0)
            pace = max(pace, tested)
            if pace > 0.0:
                pace = max(pace, since)
                left = max(1, math.ceil(left / pace)) * pace
        return max(0.0, left - since)
    except (KeyError, TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, None)
    finally:
        pass


def Run_Time_Left(row: dict[str, Any], planned: float, pace: float = 0.0, now: float = 0.0) -> str:
    """Return the training time a run still has, in words; "" without a limit or once ended.

    planned is the set limit in seconds, shown for a waiting run, which may get less in a round.
    """
    try:
        if row["state"] == "waiting":
            return f"at most {Run_Minutes(planned)}" if planned > 0.0 else ""
        left, status = Run_Seconds_Left(row, pace, now), row["status"]
        if left is None:
            endless = float(status.get("budget_seconds") or 0.0) >= 60.0 * K.NO_LIMIT_MINUTES
            return "until the others finish" if endless and row["state"] in (
                "running", "paused") else ""
        return "under a minute left" if left < 60.0 else f"{Run_Minutes(left)} left"
    except (KeyError, TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, "")
    finally:
        pass


def Run_Minutes(seconds: float) -> str:
    """Return "12 min" or "1 h 05 min"."""
    try:
        hours, minutes = divmod(round(seconds / 60.0), 60)
        return f"{hours} h {minutes:02d} min" if hours else f"{minutes} min"
    except (TypeError, ValueError, OverflowError) as exc:
        return AppLog.s_Expected(exc, "")
    finally:
        pass


def Run_End_Reason(
    row: dict[str, Any], minutes: float, wanted: int, patience: int
) -> str:
    """Return why an ended run stopped short of its generations or steps; "" when it did not.

    wanted is the set number of generations or steps, 0 for no limit.
    """
    try:
        state, status = row["state"], row["status"]
        if state == "stopped":
            return f"Stopped: {status.get('stopped_by') or 'by hand or by the finish time'}"
        if state == "interrupted":
            return "Ended without saving: the program was closed or crashed"
        if state == "failed":
            return "Ended with an error: see the run's log file"
        if state != "finished" or "trained_seconds" not in status:
            return ""
        done, unit = row["done"], "steps" if status.get("kind") == "gru" else "generations"
        if wanted and done >= wanted:
            return ""
        short = f" before {wanted:,} {unit}" if wanted else ""
        budget = float(status.get("budget_seconds") or 60.0 * minutes)
        if budget and float(status["trained_seconds"]) >= 0.97 * budget:
            return f"Time limit of {budget / 60.0:g} min reached{short}"
        if patience and status.get("kind") == "gru":
            return f"No improvement in {patience} checks{short}"
        return f"Ended early{short}: see the run's log file"
    except (KeyError, TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, "")
    finally:
        pass
