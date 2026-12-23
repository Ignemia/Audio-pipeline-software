"""Shares the length of a round among its runs."""

import json
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.training_settings import TrainingSettings


class RoundClock:
    """The minutes of the GRUs and of every other run; HYBRID 5 and NEAT 1 go on to the end.

    The schedule (RoundSchedule) says when a run starts and ends the two long ones.
    """

    FILE: str = "round.json"
    GRU: str = "gru"
    OTHERS: str = "others"
    STANDARD: dict[str, float] = {GRU: 15.0, OTHERS: 15.0}
    LOWEST: float = 1.0
    HIGHEST: float = 1440.0
    # megabytes of the graphics card that one more run takes; all GRUs train in one process
    LONG: tuple[tuple[str, int], ...] = (("hybrid", 4), ("neat", 0))
    LONG_TIMES: float = 35.0 / 15.0  # of the usual minutes, for the two long runs
    NEEDED: dict[str, float] = {"gru": 4000.0, "hybrid": 2300.0, "neat": 900.0}

    def __init__(self, store: EvolutionRunStore) -> None:
        """Bind the runs."""
        try:
            self.__m_store: EvolutionRunStore = store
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

    def m_limit(self, plan: TrainingSettings, place: tuple[str, int]) -> float:
        """Set the minutes of a NEAT or HYBRID run that starts now; returns them.

        place is (method, number). The final training of the long HYBRID run takes no longer than
        that of the others.
        """
        try:
            usual = self.m_get()[self.OTHERS]
            share = min(plan.m_get("minutes") or usual, usual)
            if place in self.LONG:
                share = usual * self.LONG_TIMES
                if plan.m_kind == "hybrid":
                    cut = plan.m_get("final_share") * min(1.0, usual / share)
                    plan.m_change({"final_share": round(cut, 2)})
            plan.m_change({"minutes": round(share, 2)})
            return share
        except Exception as exc:
            raise ValueError(f"the run has no time: {exc}") from exc
        finally:
            pass
