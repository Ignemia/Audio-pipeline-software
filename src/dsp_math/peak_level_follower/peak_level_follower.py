"""Level that rises with every peak at once and falls slowly between them."""

import math

import numpy as np

from src.dsp_math.scratch_buffer import ScratchBuffer


class PeakLevelFollower:
    """Follows levels in dB per sample: y[n] = max(x[n], y[n - 1] - fall).

    A straight fall in dB is an exponential one in amplitude. It is computed without a loop as
    y[n] + n * fall = max(x[k] + k * fall) over all k <= n.
    """

    def __init__(self, capacity: int, floor_db: float) -> None:
        """Start at floor_db, without a memory until configured."""
        try:
            self.__m_floor_db: float = floor_db
            self.__m_level_db: float = floor_db
            self.__m_fall_db: float = math.inf  # per sample
            self.__m_fallen: np.ndarray = np.zeros(max(1, capacity), dtype=np.float64)
            self.__m_work: np.ndarray = np.zeros(max(1, capacity), dtype=np.float64)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing PeakLevelFollower: {exc}") from exc
        finally:
            pass

    def m_configure(self, fall_db_per_s: float, sample_rate: int) -> bool:
        """Set how fast the level falls; the followed level is kept."""
        try:
            if sample_rate <= 0 or not math.isfinite(fall_db_per_s) or fall_db_per_s <= 0.0:
                return False
            fall_db = fall_db_per_s / float(sample_rate)
            if fall_db != self.__m_fall_db:
                self.__m_fall_db = fall_db
                self.__m_fill_fall()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_fill_fall(self) -> bool:
        """Write how far a level has fallen after 1, 2, 3.. samples."""
        try:
            count = int(self.__m_fallen.shape[0])
            self.__m_fallen[:] = np.arange(1, count + 1, dtype=np.float64) * self.__m_fall_db
            return True
        except Exception as exc:
            raise RuntimeError("PeakLevelFollower could not set its fall") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget earlier peaks."""
        try:
            self.__m_level_db = self.__m_floor_db
            return True
        except Exception:
            return False
        finally:
            pass

    def m_hold_level(self, level_db: float) -> bool:
        """Go on from level_db, as if it had been followed until now."""
        try:
            self.__m_level_db = level_db if math.isfinite(level_db) else self.__m_floor_db
            return True
        except Exception:
            return False
        finally:
            pass

    def m_follow(self, levels_db: np.ndarray) -> bool:
        """Replace the levels of a block by the followed ones."""
        try:
            count = int(levels_db.shape[0])
            if count <= 0:
                return True
            if self.__m_fallen.shape[0] < count:
                self.__m_fallen = ScratchBuffer.s_Ensure(self.__m_fallen, count)
                self.__m_work = ScratchBuffer.s_Ensure(self.__m_work, count)
                self.__m_fill_fall()
            fallen, work = self.__m_fallen[:count], self.__m_work[:count]
            np.add(levels_db, fallen, out=work)
            work[0] = max(float(work[0]), self.__m_level_db)
            np.maximum.accumulate(work, out=work)
            np.subtract(work, fallen, out=work)
            np.copyto(levels_db, work, casting="unsafe")
            return self.m_hold_level(float(work[count - 1]))
        except Exception as exc:
            raise RuntimeError(f"PeakLevelFollower failed: {exc}") from exc
        finally:
            pass
