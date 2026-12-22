"""Finish time and following rounds, scoped to TrainingRunQueue."""

from datetime import datetime, timedelta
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
    """Return the moment meant by "10:45" or "-1:30", 0 for an empty text."""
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
    except ValueError:
        raise
    finally:
        pass
