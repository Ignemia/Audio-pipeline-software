"""Keeps the queue to the set number of runners, also when that number falls during a round."""

from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder


class RunnerPlaces:
    """With fewer runners than runs at work, the runs started last save and stop.

    They wait like any other run and go on when a place is free again. GRUs train in one program,
    which is told the number itself. It also tells once that a run waits for the card's memory.
    """

    KINDS: tuple[str, ...] = ("neat", "hybrid")
    REASON: str = "fewer runners are set"

    def __init__(self) -> None:
        """Start with nothing stopped."""
        try:
            self.__m_cut: set[str] = set()  # told to stop, not yet free to go on
            self.__m_full: set[str] = set()  # runs that were said to wait for memory
        except Exception as exc:
            raise RuntimeError("Failed to initialize RunnerPlaces") from exc
        finally:
            pass

    @staticmethod
    def s_MarkActive(rows: list[dict[str, Any]], active: dict[str, Any]) -> list[dict[str, Any]]:
        """Return the rows with every started run as running.

        A run that goes on still reads "stopped" for some seconds, and would count as over.
        """
        try:
            return [{**row, "state": "running"} if row["folder"] in active
                    and row["state"] not in ("running", "paused") else row for row in rows]
        except Exception:
            raise
        finally:
            pass

    def m_keep(
        self, rows: list[dict[str, Any]], active: list[str], slots: dict[str, int],
        tried: set[str],
    ) -> list[str]:
        """Stop what is above the numbers; returns the folders told now.

        active lists the queue's own runs in the order in which they started. A run that has
        stopped for this is taken out of tried, so it may start again.
        """
        try:
            states = {row["folder"]: row["state"] for row in rows}
            for folder in [known for known in self.__m_cut if known not in active]:
                if states.get(folder) == "stopped":
                    tried.discard(folder)
                self.__m_cut.discard(folder)
            kinds = {row["folder"]: row["spec"].get("kind") for row in rows}
            told: list[str] = []
            for kind in self.KINDS:
                busy = [f for f in active if kinds.get(f) == kind and f not in self.__m_cut
                        and states.get(f) != "finished"]
                for folder in busy[max(0, slots.get(kind, 0)) :]:
                    link = EvolutionRunFolder(Path(folder))
                    if link.m_send_command(link.STOP, self.REASON):
                        self.__m_cut.add(folder)
                        told.append(folder)
                        print(f"{Path(folder).name} stops: {self.REASON}", flush=True)
            return told
        except Exception:
            raise
        finally:
            pass

    def m_say_full(self, row: dict[str, Any]) -> bool:
        """Say once that a run waits for the card; True when it was said now."""
        try:
            if row["folder"] in self.__m_full:
                return False
            self.__m_full.add(row["folder"])
            print(f"{row['name']} waits: the graphics card has no room for it", flush=True)
            return True
        except Exception:
            raise
        finally:
            pass
