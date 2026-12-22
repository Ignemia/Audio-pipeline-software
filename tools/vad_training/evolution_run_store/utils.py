"""What the window says about a run: the size of its network and why it ended."""

from typing import Any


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
            links = 3 * units * (inputs + units) + (depth - 1) * 3 * units * 2 * units
            return {"neurons": depth * units, "links": links + units * outputs}
        return {"neurons": len(model["layers"]) - outputs, "links": len(model["links"])}
    except (KeyError, TypeError, ValueError):
        return None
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
