"""Shares the length of a round among its runs."""

import json
import math
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.round_pipeline import RoundPipeline
from tools.vad_training.training_settings import TrainingSettings


class RoundClock:
    """A round has two parts: GRU, then HYBRID and NEAT together. Each lasts the set minutes.

    All GRUs train in one process and end together. Of the other runs only some train at a time:
    never more than their runners, and no more than the graphics card has memory for. So they take
    turns, and a run gets the time of one turn. NEAT begins a little later (RoundPipeline).
    """

    FILE: str = "round.json"
    GRU: str = "gru"
    OTHERS: str = "others"
    STANDARD: dict[str, float] = {GRU: 15.0, OTHERS: 15.0}
    LOWEST: float = 1.0
    HIGHEST: float = 1440.0
    # megabytes of the graphics card that one more run takes; all GRUs train in one process
    NEEDED: dict[str, float] = {"gru": 4000.0, "hybrid": 2300.0, "neat": 900.0}

    def __init__(self, store: EvolutionRunStore, governor: GpuGovernor | None = None) -> None:
        """Bind the runs; without a governor the card's memory does not count."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_governor: GpuGovernor | None = governor
        except Exception as exc:
            raise RuntimeError("Failed to initialize RoundClock") from exc
        finally:
            pass

    def m_get(self) -> dict[str, float]:
        """Return the minutes of both parts of a round."""
        try:
            path = self.__m_store.m_root / self.FILE
            stored = json.loads(EvolutionRunFolder.s_Read(path)) if path.is_file() else {}
            return {part: min(self.HIGHEST, max(self.LOWEST, float(stored.get(part, standard))))
                    for part, standard in self.STANDARD.items()}
        except (OSError, TypeError, ValueError, AttributeError):
            return dict(self.STANDARD)
        finally:
            pass

    def m_set(self, minutes: dict[str, Any]) -> dict[str, float]:
        """Store other minutes for runs that start from now on; returns what counts now."""
        try:
            values = {**self.m_get(), **{part: float(value) for part, value in minutes.items()}}
            if not all(self.LOWEST <= value <= self.HIGHEST for value in values.values()):
                raise ValueError
            path: Path = self.__m_store.m_root / self.FILE
            EvolutionRunFolder.s_Write(path, json.dumps(values, indent=1).encode("utf-8"))
            return values
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"Enter minutes from {self.LOWEST:g} to {self.HIGHEST:g}"
            ) from exc
        finally:
            pass

    def m_limit(self, plan: TrainingSettings, slots: dict[str, int], active: set[str]) -> float:
        """Give a HYBRID or NEAT run that starts now its share; its own limit may be shorter."""
        try:
            rows = [row for _, group in self.__m_store.m_read_phases() for row in group]
            kinds = {row["folder"]: row["spec"].get("kind", "") for row in rows}
            room = math.inf
            if self.__m_governor is not None:  # what runs under way hold belongs to the round
                held = sum(self.NEEDED.get(kinds.get(folder, ""), 0.0) for folder in active)
                own = self.NEEDED.get(plan.m_kind, 0.0)  # the queue has just kept this for it
                room = self.__m_governor.m_room() + held + own
            share = self.m_minutes(plan.m_kind, list(kinds.values()), slots, room)
            share = min(plan.m_get("minutes") or share, share)
            plan.m_change({"minutes": round(share, 2)})
            return share
        except Exception as exc:
            raise ValueError(f"the round's time cannot be shared: {exc}") from exc
        finally:
            pass

    def m_minutes(
        self, kind: str, kinds: list[str], slots: dict[str, int], room: float = math.inf
    ) -> float:
        """Return the minutes of one HYBRID or NEAT run.

        kinds names the method of every run of the round, room is the card's memory for training.
        """
        try:
            whole = self.m_get()[self.OTHERS]
            turns: dict[str, int] = {}
            for name in ("hybrid", "neat"):  # HYBRID starts first and takes the memory it needs
                count, wanted = kinds.count(name), min(slots.get(name, 0), kinds.count(name))
                if not wanted:
                    continue
                needed = self.NEEDED[name]
                fitting = wanted if math.isinf(room) else min(wanted, int(max(room, 0) // needed))
                together = max(1, fitting)
                turns[name] = math.ceil(count / together)
                room -= together * needed
            minutes = whole / turns.get(kind, 1)
            if kind == "neat" and "hybrid" in turns:
                late = RoundPipeline.HEAD_START * whole / turns["hybrid"]
                minutes = (whole - late) / turns.get(kind, 1)
            return max(self.LOWEST, minutes)
        except Exception as exc:
            raise ValueError(f"no share for {kind}: {exc}") from exc
        finally:
            pass
