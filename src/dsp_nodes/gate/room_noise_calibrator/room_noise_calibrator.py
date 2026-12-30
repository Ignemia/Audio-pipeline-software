"""Timed measurement of the room that proposes the two gate thresholds."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspUnitConverter, ScratchBuffer
from src.dsp_nodes.gate.enums import CalibrationOutcome
from src.dsp_nodes.gate.gate_constants import GateConstants


class RoomNoiseCalibrator:
    """Collects the 95th percentile of each block for a set time, on the audio thread.

    The thresholds lie a fixed offset above the 95th percentile of all collected blocks.
    Silence and a level that varies like speech give an outcome, but no thresholds.
    """

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Pre-allocate the list of block levels; nothing is measured until m_start."""
        try:
            self.__m_sample_rate: int = sample_rate
            self.__m_is_running: bool = False
            self.__m_target_samples: int = 0
            self.__m_collected_samples: int = 0
            self.__m_block_levels: np.ndarray = np.zeros(
                GateConstants.CAL_MAX_BLOCKS, dtype=np.float32
            )
            self.__m_block_count: int = 0
            self.__m_work: np.ndarray = np.zeros(
                GateConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
            )
            self.__m_thresholds: tuple[float, float] | None = None
            self.__m_outcome: CalibrationOutcome | None = None
            if not self.m_configure(sample_rate):
                raise RuntimeError("Failed configuring RoomNoiseCalibrator")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing RoomNoiseCalibrator: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Count the time of the next measurement at sample_rate."""
        try:
            self.__m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self, duration_ms: float = GateConstants.CAL_DEFAULT_MS) -> bool:
        """Begin a new measurement of duration_ms and forget the last one."""
        try:
            if not self.m_cancel():
                return False
            length_ms = DspUnitConverter.s_Clamp(
                float(duration_ms), GateConstants.CAL_MIN_MS, GateConstants.CAL_MAX_MS
            )
            self.__m_target_samples = max(
                1, DspUnitConverter.s_MsToSamples(length_ms, self.__m_sample_rate)
            )
            self.__m_is_running = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_cancel(self) -> bool:
        """Drop a running measurement and a result that nobody took yet."""
        try:
            self.__m_is_running = False
            self.__m_target_samples = 0
            self.__m_collected_samples = 0
            self.__m_block_count = 0
            self.__m_thresholds = None
            self.__m_outcome = None
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while a measurement still collects levels."""
        try:
            return self.__m_is_running
        except Exception:
            return False
        finally:
            pass

    def m_take_outcome(self) -> CalibrationOutcome | None:
        """Return once how the measurement ended, None while there is nothing new."""
        try:
            outcome = self.__m_outcome
            self.__m_outcome = None
            return outcome
        except Exception:
            return None
        finally:
            pass

    def m_take_thresholds(self) -> tuple[float, float] | None:
        """Return the measured (open_db, close_db) once, else None."""
        try:
            thresholds = self.__m_thresholds
            self.__m_thresholds = None
            return thresholds
        except Exception:
            return None
        finally:
            pass

    def m_feed(self, levels_db: np.ndarray, count: int) -> bool:
        """Take the detector levels of one block; True when this block ends the measurement."""
        try:
            if not self.__m_is_running or count <= 0:
                return False
            if self.__m_block_count < GateConstants.CAL_MAX_BLOCKS:
                self.__m_block_levels[self.__m_block_count] = self.__m_get_block_level(
                    levels_db[:count]
                )
                self.__m_block_count += 1
            self.__m_collected_samples += count
            if (
                self.__m_collected_samples < self.__m_target_samples
                and self.__m_block_count < GateConstants.CAL_MAX_BLOCKS
            ):
                return False
            self.__m_is_running = False
            self.__m_outcome = self.__m_judge_levels()
            if self.__m_outcome == CalibrationOutcome.DONE:
                self.__m_thresholds = self.__m_compute_thresholds()
            return True
        except Exception as exc:
            self.__m_is_running = False
            raise RuntimeError(f"Room calibration failed: {exc}") from exc
        finally:
            pass

    def __m_get_block_level(self, levels_db: np.ndarray) -> float:
        """Return the 95th percentile of one block, sorted in the work array, not in a new one."""
        try:
            count = int(levels_db.shape[0])
            self.__m_work = ScratchBuffer.s_Ensure(self.__m_work, count)
            work = self.__m_work[:count]
            np.copyto(work, levels_db)
            return float(np.percentile(work, GateConstants.CAL_PERCENTILE, overwrite_input=True))
        except Exception as exc:
            raise RuntimeError(f"Room level of a block failed: {exc}") from exc
        finally:
            pass

    def __m_judge_levels(self) -> CalibrationOutcome:
        """Tell a room from a muted microphone and from someone talking.

        This changes the order of the collected levels, which nobody needs.
        """
        try:
            collected = self.__m_block_levels[: self.__m_block_count]
            low_db, room_db = np.percentile(
                collected,
                (GateConstants.CAL_LOW_PERCENTILE, GateConstants.CAL_PERCENTILE),
                overwrite_input=True,
            )
            if room_db <= GateConstants.CAL_MIN_ROOM_DBFS:
                return CalibrationOutcome.SILENT
            if room_db - low_db > GateConstants.CAL_MAX_SPREAD_DB:
                return CalibrationOutcome.UNSTEADY
            return CalibrationOutcome.DONE
        except Exception as exc:
            raise RuntimeError(f"Room levels were not judged: {exc}") from exc
        finally:
            pass

    def __m_compute_thresholds(self) -> tuple[float, float]:
        """Return (open_db, close_db) above the 95th percentile of the collected blocks."""
        try:
            collected = self.__m_block_levels[: self.__m_block_count]
            room_db = float(
                np.percentile(collected, GateConstants.CAL_PERCENTILE, overwrite_input=True)
            )
            open_db = round(
                DspUnitConverter.s_Clamp(
                    room_db + GateConstants.CAL_OPEN_OFFSET_DB,
                    GateConstants.MIN_THRESH_DB,
                    GateConstants.MAX_THRESH_DB,
                ),
                GateConstants.CAL_DECIMALS,
            )
            close_db = round(
                DspUnitConverter.s_Clamp(
                    room_db + GateConstants.CAL_CLOSE_OFFSET_DB,
                    GateConstants.MIN_THRESH_DB,
                    open_db,
                ),
                GateConstants.CAL_DECIMALS,
            )
            return (open_db, close_db)
        except Exception as exc:
            raise RuntimeError(f"Room threshold computation failed: {exc}") from exc
        finally:
            pass
