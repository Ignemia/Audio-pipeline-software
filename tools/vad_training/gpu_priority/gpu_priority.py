"""Lets one network's training go before the others on the graphics card."""

import time
from pathlib import Path

from tools.vad_training.evolution_run_folder import EvolutionRunFolder


class GpuPriority:
    """The window names a network in a file; the trainings read it while they work.

    The favourite says that it works. As long as it does, the others aim at a lower load and so
    rest far more. Whenever it does not use the card, they have it for themselves.
    """

    FILE: str = "priority.txt"
    BEAT: str = "priority.beat"
    STEP_BACK: float = 0.15  # of the card: how much earlier the others begin to rest
    FRESH: float = 10.0  # seconds without a sign until the favourite counts as not working

    __s_m_mine: "GpuPriority | None" = None

    def __init__(self, root: Path, column: str = "") -> None:
        """Bind the specialists' folder and, in a training, the network that it trains."""
        try:
            self.__m_root: Path = Path(root)
            self.__m_column: str = column
        except Exception as exc:
            raise RuntimeError("Failed to initialize GpuPriority") from exc
        finally:
            pass

    @staticmethod
    def s_Join(root: Path, column: str) -> bool:
        """Training: say what this process trains; its governors ask s_StepBack from now on."""
        try:
            GpuPriority.__s_m_mine = GpuPriority(root, column) if column else None
            return bool(column)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_StepBack() -> float:
        """Return how far below the limit this process has to stay; 0 outside the specialists."""
        try:
            mine = GpuPriority.__s_m_mine
            return 0.0 if mine is None else mine.m_step_back()
        except Exception:
            return 0.0
        finally:
            pass

    def m_get(self) -> str:
        """Return the favourite's column, or an empty text."""
        try:
            return EvolutionRunFolder.s_Read(self.__m_root / self.FILE).decode("utf-8").strip()
        except (OSError, ValueError):
            return ""
        finally:
            pass

    def m_toggle(self, column: str) -> str:
        """Window: make a network the favourite, or no longer; returns the favourite."""
        try:
            chosen = "" if self.m_get() == column else column
            self.__m_root.mkdir(parents=True, exist_ok=True)
            EvolutionRunFolder.s_Write(self.__m_root / self.FILE, chosen.encode("utf-8"))
            return chosen
        except OSError:
            return self.m_get()
        finally:
            pass

    def m_step_back(self) -> float:
        """Training: give the favourite's sign of life, or look for it."""
        try:
            favourite, beat = self.m_get(), self.__m_root / self.BEAT
            if not favourite or not self.__m_column:
                return 0.0
            if favourite == self.__m_column:
                beat.touch()
                return 0.0
            return self.STEP_BACK if time.time() - beat.stat().st_mtime < self.FRESH else 0.0
        except OSError:
            return 0.0
        finally:
            pass
