"""Noise floor from the quietest moments, for a start while somebody talks."""

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants, DspUnitConverter
from src.dsp_nodes.gate.gate_constants import GateConstants


class StartNoiseFloor:
    """Lowest short level since the start: the gaps between words show the room noise."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Start without a level."""
        try:
            self.__m_piece_len: int = 1
            self.__m_count: int = 0
            self.__m_sum_db: float = DspConstants.ZERO
            self.__m_lowest_db: float = DspConstants.ZERO
            self.__m_is_active: bool = False
            if not self.m_configure(sample_rate):
                raise RuntimeError("Failed configuring StartNoiseFloor")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing StartNoiseFloor: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Set the length of a piece for sample_rate."""
        try:
            self.__m_piece_len = max(
                1, DspUnitConverter.s_MsToSamples(GateConstants.FLOOR_START_PIECE_MS, sample_rate)
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget all levels."""
        try:
            self.__m_count = 0
            self.__m_sum_db = DspConstants.ZERO
            self.__m_lowest_db = DspConstants.ZERO
            self.__m_is_active = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_add_block(self, mean_db: float, count: int) -> bool:
        """Take in a block; True when it completed a piece."""
        try:
            self.__m_sum_db += mean_db * float(count)
            self.__m_count += count
            if self.__m_count < self.__m_piece_len:
                return False
            self.__m_lowest_db = min(self.__m_lowest_db, self.__m_sum_db / float(self.__m_count))
            self.__m_count = 0
            self.__m_sum_db = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_active(self, is_active: bool) -> bool:
        """Choose whether the noise floor comes from here."""
        try:
            self.__m_is_active = is_active
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return True while the noise floor comes from here."""
        try:
            return self.__m_is_active
        except Exception:
            return False
        finally:
            pass

    def m_get_floor_dbfs(self, is_first_window: bool) -> float:
        """Return the floor; a level too loud for noise counts only after the first window."""
        try:
            ceiling_db = GateConstants.FLOOR_STATIONARY_CEILING_DBFS
            if is_first_window and self.__m_lowest_db > ceiling_db:
                return GateConstants.FLOOR_INIT_DBFS
            return DspUnitConverter.s_Clamp(
                self.__m_lowest_db + GateConstants.FLOOR_START_LIFT_DB,
                GateConstants.FLOOR_INIT_DBFS,
                ceiling_db,
            )
        except Exception:
            return GateConstants.FLOOR_INIT_DBFS
        finally:
            pass
