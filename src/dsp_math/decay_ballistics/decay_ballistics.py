"""Instant rise and limited fall for a whole spectrum."""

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
