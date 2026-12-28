"""Lets one network's training go before the others on the graphics card."""

import json
import math
import time
from pathlib import Path

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder


class GpuPriority:
    """The window names a network in a file; the trainings read it while they work.

    Every training says that it works. As long as the favourite does, the others aim at a lower
    load and so rest far more. Whenever it does not use the card, they have it for themselves.
    Without a favourite the priorities of the sounds decide in the same way, but by degrees.
    """

    FILE: str = "priority.txt"  # the favourite
    SHARES: str = "priorities.json"
    EQUAL: dict[str, float] = {"speech": 25.0, "whisper": 25.0, "singing": 25.0, "noise": 25.0}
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
        except Exception as exc:
            return AppLog.s_Handled(exc, 0.0)
        finally:
            pass

    def m_get(self) -> str:
        """Return the favourite's column, or an empty text."""
        try:
            return EvolutionRunFolder.s_Read(self.__m_root / self.FILE).decode("utf-8").strip()
        except (OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, "")
        finally:
            pass

    def m_toggle(self, column: str) -> str:
        """Window: make a network the favourite, or no longer; returns the favourite."""
        try:
            chosen = "" if self.m_get() == column else column
            self.__m_root.mkdir(parents=True, exist_ok=True)
            EvolutionRunFolder.s_Write(self.__m_root / self.FILE, chosen.encode("utf-8"))
            return chosen
        except OSError as exc:
            return AppLog.s_Expected(exc, self.m_get())
        finally:
            pass

    def m_shares(self) -> dict[str, float]:
        """Return the priority of every sound in percent; standard where none is stored."""
        try:
            stored = json.loads(EvolutionRunFolder.s_Read(self.__m_root / self.SHARES))
            return {name: float(stored.get(name, share)) for name, share in self.EQUAL.items()}
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            return AppLog.s_Expected(exc, dict(self.EQUAL))
        finally:
            pass

    def m_set_shares(self, shares: dict[str, float]) -> bool:
        """Window: store the priorities; the trainings follow at once."""
        try:
            if set(shares) != set(self.EQUAL) or min(shares.values()) < 0.0:
                raise ValueError("every sound needs a priority, 0 or more")
            self.__m_root.mkdir(parents=True, exist_ok=True)
            content = json.dumps(shares, indent=1).encode("utf-8")
            return EvolutionRunFolder.s_Write(self.__m_root / self.SHARES, content).is_file()
        except (OSError, ValueError):
            raise
        finally:
            pass

    def m_order(self, column: str, turn: int) -> tuple[bool, float]:
        """Return a key by which waiting networks are sorted: the favourite, then by priority.

        turn is the round that would begin. Twice the priority gives twice as many rounds, so
        nobody waits forever except at 0 %.
        """
        try:
            share = self.m_shares().get(column, 0.0)
            return column != self.m_get(), turn / share if share > 0.0 else math.inf
        except Exception:
            raise
        finally:
            pass

    def __m_works(self, column: str) -> bool:
        """True when a network's training gave a sign of life a moment ago."""
        try:
            age = time.time() - (self.__m_root / f"{self.BEAT}.{column}").stat().st_mtime
            return age < self.FRESH
        except OSError as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def m_step_back(self) -> float:
        """Training: give a sign of life, and return how much room those before it need.

        The favourite needs all of it, else the one with the highest priority that works now;
        the less a network has beside that, the further it steps back.
        """
        try:
            if not self.__m_column:
                return 0.0
            (self.__m_root / f"{self.BEAT}.{self.__m_column}").touch()
            favourite = self.m_get()
            if favourite == self.__m_column:
                return 0.0
            if favourite and self.__m_works(favourite):
                return self.STEP_BACK
            shares = self.m_shares()
            mine = shares.get(self.__m_column)
            most = max((share for name, share in shares.items() if self.__m_works(name)),
                       default=0.0)
            if mine is None or most <= 0.0:
                return 0.0
            return self.STEP_BACK * max(0.0, 1.0 - mine / most)
        except OSError as exc:
            return AppLog.s_Expected(exc, 0.0)
        finally:
            pass
