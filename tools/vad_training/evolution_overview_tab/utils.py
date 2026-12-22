"""Text for the overview of a run."""

from typing import Any


def Overview_Layer_Search(status: dict[str, Any]) -> list[str]:
    """Return the lines about a HYBRID's search for its number of layers; none without one."""
    try:
        table = status.get("layer_search") or []
        if len(table) < 2:
            return []
        active = [entry for entry in table if entry["active"]]
        losses = ", ".join(f"{entry['layers']}: {entry['loss']:.3f}" for entry in table)
        if len(active) == 1:
            title = f"Number of layers found: {active[0]['layers']}"
        else:
            left = ", ".join(str(entry["layers"]) for entry in active)
            title = f"Looking for the best number of layers, still in: {left}"
        return [title, f"Error by layers: {losses}"]
    except Exception:
        return []
    finally:
        pass
