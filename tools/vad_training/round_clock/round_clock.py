"""Shares the length of a round among its runs."""

import json
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.training_settings import TrainingSettings


class RoundClock:
    """What can be set for a round: its minutes, the copy search, passing networks on and the card.

    The schedule (RoundSchedule) says when a run starts and ends the two long ones.
    """

    FILE: str = "round.json"
    GRU: str = "gru"
    OTHERS: str = "others"
    COPY: str = "copy_at"  # minute of the GRU training at which the best one is copied
    SEARCH: str = "search"  # for trying smaller versions of that copy
    LONG: str = "long"  # HYBRID 5 and NEAT 1, at most
    VERSIONS: str = "versions"  # of the copied GRU that the search tries
    BATCH: str = "batch"
    FINALISTS: str = "finalists"
    NEURONS_MIN: str = "neurons_min"
    NEURONS_MAX: str = "neurons_max"
    LINKS_MIN: str = "links_min"
    LINKS_MAX: str = "links_max"
    SCREEN: str = "screen"  # % of the search time for trying versions
    SHARED: str = "shared"  # networks a HYBRID best becomes in a NEAT run
    PROTECTED: str = "protected"  # generations they are kept
    GUEST_NEURONS: str = "guest_neurons"  # most for a network to enter NEAT unchanged
    CARD: str = "card"  # most of the graphics card, %
    NEEDS_GRU: str = "needs_gru"  # megabytes that one more run takes; all GRUs are one process
    NEEDS_HYBRID: str = "needs_hybrid"
    NEEDS_NEAT: str = "needs_neat"
    HUNG: str = "hung"  # minutes of silence after which a run is ended
    # name: standard, least, most
    VALUES: dict[str, tuple[float, float, float]] = {
        GRU: (15.0, 1.0, 1440.0), OTHERS: (15.0, 1.0, 1440.0), COPY: (9.5, 0.0, 1440.0),
        SEARCH: (5.0, 0.1, 1440.0), LONG: (35.0, 1.0, 1440.0),
        VERSIONS: (500, 1, 5000), BATCH: (24, 1, 200), FINALISTS: (6, 1, 48),
        NEURONS_MIN: (8, 1, 1000), NEURONS_MAX: (96, 1, 1000),
        LINKS_MIN: (256, 8, 100_000), LINKS_MAX: (4096, 8, 100_000), SCREEN: (60, 1, 95),
        SHARED: (20, 2, 200), PROTECTED: (10, 1, 1000), GUEST_NEURONS: (64, 0, 160),
        CARD: (80, 20, 95), NEEDS_GRU: (4000, 0, 100_000), NEEDS_HYBRID: (2300, 0, 100_000),
        NEEDS_NEAT: (900, 0, 100_000), HUNG: (15, 1, 1440),
    }
    STANDARD: dict[str, float] = {name: float(value[0]) for name, value in VALUES.items()}
    LOWEST: float = 1.0  # minutes of a part of a round
    HIGHEST: float = 1440.0
    # megabytes of the graphics card that one more run takes; all GRUs train in one process
    LONG_RUNS: tuple[tuple[str, int], ...] = (("hybrid", 4), ("neat", 0))

    def __init__(self, store: EvolutionRunStore) -> None:
        """Bind the runs."""
        try:
            self.__m_store: EvolutionRunStore = store
        except Exception as exc:
            raise RuntimeError("Failed to initialize RoundClock") from exc
        finally:
            pass

    def m_get(self) -> dict[str, float]:
        """Return the minutes of every part of a round."""
        try:
            path = self.__m_store.m_root / self.FILE
            stored = json.loads(EvolutionRunFolder.s_Read(path)) if path.is_file() else {}
            return {name: min(most, max(least, float(stored.get(name, standard))))
                    for name, (standard, least, most) in self.VALUES.items()}
        except (OSError, TypeError, ValueError, AttributeError):
            return dict(self.STANDARD)
        finally:
            pass

    def m_set(self, changes: dict[str, Any]) -> dict[str, float]:
        """Store other values; returns what counts now."""
        wrong = "Enter numbers"
        try:
            values = self.m_get()
            for name, value in changes.items():
                _, least, most = self.VALUES[name]
                if not least <= float(value) <= most:
                    wrong = f"{name.replace('_', ' ')}: enter {least:g} to {most:g}"
                    raise ValueError
                values[name] = float(value)
            path: Path = self.__m_store.m_root / self.FILE
            EvolutionRunFolder.s_Write(path, json.dumps(values, indent=1).encode("utf-8"))
            return values
        except (TypeError, ValueError, KeyError) as exc:
            raise ValueError(wrong) from exc
        finally:
            pass

    def m_limit(self, plan: TrainingSettings, place: tuple[str, int]) -> float:
        """Set the minutes of a NEAT or HYBRID run that starts now; returns them.

        place is (method, number). The final training of the long HYBRID run takes no longer than
        that of the others.
        """
        try:
            minutes = self.m_get()
            usual = minutes[self.OTHERS]
            share = min(plan.m_get("minutes") or usual, usual)
            if place in self.LONG_RUNS:
                share = max(usual, minutes[self.LONG])
                if plan.m_kind == "hybrid":
                    cut = plan.m_get("final_share") * min(1.0, usual / share)
                    plan.m_change({"final_share": round(cut, 2)})
            plan.m_change({"minutes": round(share, 2)})
            return share
        except Exception as exc:
            raise ValueError(f"the run has no time: {exc}") from exc
        finally:
            pass
