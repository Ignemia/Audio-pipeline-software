"""What the window says about a run: where it is, its network's size and why it ended."""

import json
import time
from pathlib import Path
from typing import Any

from tools.vad_training.formant_training_constants import FormantTrainingConstants as K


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
            return {"neurons": sum(widths), "links": links + widths[-1] * outputs}
        return {"neurons": len(model["layers"]) - outputs, "links": len(model["links"])}
    except (KeyError, TypeError, ValueError):
        return None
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
    except (OSError, ValueError, TypeError, AttributeError):
        return None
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
    except (KeyError, TypeError, ValueError):
        return str(row.get("at", ""))
    finally:
        pass


def Run_Time_Left(row: dict[str, Any], planned: float, now: float = 0.0) -> str:
    """Return the training time a run still has, in words; "" without a limit or once ended.

    planned is the set limit in seconds, shown for a waiting run, which may get less in a round;
    now 0 reads the clock. A running or paused run tells its own limit in its status, a GRU the
    time that all of them have left together. Between two writes of a running one
    the time since the last is taken off, but at most two minutes: after that nobody knows
    whether it still trained.
    """
    try:
        state, status = row["state"], row["status"]
        if state == "waiting":
            return f"at most {Run_Minutes(planned)}" if planned > 0.0 else ""
        limit = float(status.get("budget_seconds") or 0.0)
        shared = status.get("left_seconds")
        if state not in ("running", "paused") or (limit <= 0.0 and shared is None):
            return ""
        if shared is None and limit >= 60.0 * K.NO_LIMIT_MINUTES:
            return "until the others finish"
        left = limit - float(status.get("trained_seconds") or 0.0)
        left = left if shared is None else float(shared)
        if state == "running" and not status.get("waiting"):
            silent = (now or time.time()) - float(status.get("updated") or 0.0)
            left -= min(120.0, max(0.0, silent))
        return "under a minute left" if left < 60.0 else f"{Run_Minutes(left)} left"
    except (KeyError, TypeError, ValueError):
        return ""
    finally:
        pass


def Run_Minutes(seconds: float) -> str:
    """Return "12 min" or "1 h 05 min"."""
    try:
        hours, minutes = divmod(round(seconds / 60.0), 60)
        return f"{hours} h {minutes:02d} min" if hours else f"{minutes} min"
    except (TypeError, ValueError, OverflowError):
        return ""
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
    except (KeyError, TypeError, ValueError):
        return ""
    finally:
        pass
