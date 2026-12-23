"""Ends training processes that hang."""

from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.training_run_queue.utils import Queue_Patience, Queue_Silent


class RunWatch:
    """A process that says nothing for too long would keep its runner taken for ever."""

    def __init__(self, store: EvolutionRunStore) -> None:
        """Bind the runs."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_signs: dict[str, tuple[Any, float, float]] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize RunWatch") from exc
        finally:
            pass

    def m_end_silent(
        self, rows: list[dict[str, Any]], active: dict[str, Any], translator: Any, translation: Path
    ) -> bool:
        """End own processes that hang: their runner would stay taken for ever."""
        try:
            hung = 60.0 * RoundClock(self.__m_store).m_get()[RoundClock.HUNG]
            working = dict(active)
            looks = [
                (row["folder"], row["status"].get("updated"),
                 Queue_Patience(self.__m_store, row, hung))
                for row in rows if row["folder"] in working
            ]
            if translator is not None:
                name = str(translation)
                status = EvolutionRunFolder(translation).m_read_status()
                looks.append((name, status.get("updated"), hung))
                working[name] = translator
            for folder in Queue_Silent(looks, self.__m_signs):
                print(f"{folder} says nothing any more and is ended", flush=True)
                working[folder].kill()
            return True
        except Exception:
            raise
        finally:
            pass
