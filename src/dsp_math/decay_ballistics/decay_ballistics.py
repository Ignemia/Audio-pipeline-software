"""Instant rise and limited fall for a whole spectrum or a single level."""

import math

import numpy as np


class DecayBallistics:
    """Holds the displayed levels: they rise at once and fall at a fixed rate."""

    def __init__(self, band_count: int, fall_db_per_s: float, floor_db: float) -> None:
        """Start with every band at the floor."""
        try:
            self.__m_fall_db_per_s: float = max(0.0, fall_db_per_s)
            self.__m_floor_db: float = floor_db
            self.__m_shown_db: np.ndarray = np.full(max(0, band_count), floor_db)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DecayBallistics: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_StepLevel(
        shown_db: float,
        level_db: float,
        fall_db_per_s: float,
        elapsed_s: float,
        floor_db: float,
    ) -> float:
        """One level with the same ballistics; plain numbers, so it may run on the audio thread."""
        try:
            held_db = shown_db
            if fall_db_per_s > 0.0 and math.isfinite(elapsed_s) and elapsed_s > 0.0:
                held_db -= fall_db_per_s * elapsed_s
            held_db = max(held_db, floor_db)
            return level_db if level_db > held_db else held_db  # a NaN level never wins
        except Exception as exc:
            raise RuntimeError("DecayBallistics.s_StepLevel failed") from exc
        finally:
            pass

    def m_update(self, levels_db: np.ndarray, elapsed_s: float) -> np.ndarray:
        """Return a copy of the displayed levels after elapsed_s with these new levels."""
        try:
            if self.__m_fall_db_per_s > 0.0 and math.isfinite(elapsed_s) and elapsed_s > 0.0:
                self.__m_shown_db -= self.__m_fall_db_per_s * elapsed_s
            np.maximum(self.__m_shown_db, self.__m_floor_db, out=self.__m_shown_db)
            # fmax ignores NaN, so one broken block cannot stick on the display.
            np.fmax(self.__m_shown_db, levels_db, out=self.__m_shown_db)
            return self.__m_shown_db.copy()
        except Exception as exc:
            raise RuntimeError("DecayBallistics.m_update failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Put every band back to the floor."""
        try:
            self.__m_shown_db.fill(self.__m_floor_db)
            return True
        except Exception:
            return False
        finally:
            pass
