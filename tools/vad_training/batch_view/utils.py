"""What the lists of batches say."""

from typing import Any

from tools.app_log import AppLog


def Batch_Past(
    records: list[dict[str, Any]], pages: list[dict[str, Any]], number: int, batch: int
) -> list[dict[str, Any]]:
    """Return the generations of a batch, the oldest first; pages are those of generation number.

    Only since its sounds were drawn: errors on other sounds cannot be compared.
    """
    try:
        found = []
        same = records[-1].get("batch") if records else None
        for record in records:
            errors, sizes = record.get("batches") or [], record.get("batch_sizes") or []
            if record.get("batch") == same and batch < len(errors):
                found.append({"at": int(record["generation"]), "error": float(errors[batch]),
                              "size": sizes[batch] if batch < len(sizes) else None})
        if batch < len(pages) and all(one["at"] != number for one in found):
            page = pages[batch]
            found.append({"at": number, "error": float(page["error"]),
                          "size": [page["neurons"], page["links"]]})
        return found
    except (KeyError, TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, [])
    finally:
        pass


def Batch_Size(one: dict[str, Any]) -> str:
    """Return neurons and connections in short."""
    try:
        return f"{one['size'][0]} / {one['size'][1]:,}" if one["size"] else ""
    except (IndexError, KeyError, TypeError) as exc:
        return AppLog.s_Expected(exc, "")
    finally:
        pass


def Batch_Lines(
    past: list[list[dict[str, Any]]], number: int, tested: int, testing: bool
) -> list[tuple[str, tuple[str, ...], str]]:
    """Return a line per batch: the state in generation number, and the best one so far."""
    try:
        lines: list[tuple[str, tuple[str, ...], str]] = []
        for batch, known in enumerate(past):
            now = next((one for one in known if one["at"] == number), None)
            best = min(known, key=lambda one: one["error"], default=None)
            if now is not None:
                state, tone = f"{now['error']:.3f}", "good" if now is best else ""
            elif testing and batch == tested:
                state, tone = "testing", "busy"
            elif testing and batch > tested:
                state, tone = "waits", "quiet"
            else:
                state, tone = "done", ""
            told = ("", "", "") if best is None else (
                f"{best['error']:.3f}", str(best["at"]), Batch_Size(best))
            lines.append((str(batch), (str(batch + 1), state, *told), tone))
        return lines
    except (KeyError, TypeError) as exc:
        return AppLog.s_Expected(exc, [])
    finally:
        pass


def Batch_Generations(known: list[dict[str, Any]]) -> list[tuple[str, tuple[str, ...], str]]:
    """Return a line per generation of a batch, the newest on top."""
    try:
        lines, lowest = [], float("inf")
        for one in known:
            ahead = one["error"] < lowest
            lowest = min(lowest, one["error"])
            lines.append((str(one["at"]), (str(one["at"]), f"{one['error']:.3f}", Batch_Size(one),
                                           "new best" if ahead else ""), "good" if ahead else ""))
        return lines[::-1]
    except (KeyError, TypeError) as exc:
        return AppLog.s_Expected(exc, [])
    finally:
        pass
