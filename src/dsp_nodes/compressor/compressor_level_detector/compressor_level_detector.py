"""Causal IIR RMS / Peak downward detector and independent 28 ms slow-RMS upward detector."""

import numpy as np
from scipy import signal

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    ScratchBuffer,
)
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.enums import CompressorDetectMode


class CompressorLevelDetector:
    """C-speed lfilter RMS/Peak downward detector paired with 28 ms slow-RMS upward detector."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        mode: CompressorDetectMode = CompressorDetectMode.RMS,
        rms_window_ms: float = CompressorConstants.DEFAULT_RMS_WINDOW_MS,
        capacity: int = CompressorConstants.INITIAL_SCRATCH_CAPACITY,
    ) -> None:
        """Initialize downward/upward IIR RMS detectors and pre-allocated buffers."""
        try:
            self.__m_mode: CompressorDetectMode = mode
            self.__m_capacity: int = max(1, capacity)
            self.__m_b_down: np.ndarray = np.ones(1, dtype=np.float64)
            self.__m_a_down: np.ndarray = np.array(
                [DspConstants.UNITY, DspConstants.ZERO], dtype=np.float64
            )
            self.__m_zi_down: np.ndarray = np.zeros(1, dtype=np.float64)
            self.__m_b_up: np.ndarray = np.ones(1, dtype=np.float64)
            self.__m_a_up: np.ndarray = np.array(
                [DspConstants.UNITY, DspConstants.ZERO], dtype=np.float64
            )
            self.__m_zi_up: np.ndarray = np.zeros(1, dtype=np.float64)
            self.__m_work_f64: np.ndarray = np.zeros(self.__m_capacity, dtype=np.float64)
            if not self.m_configure(
                sample_rate=sample_rate, mode=mode, rms_window_ms=rms_window_ms
            ):
                raise RuntimeError("Failed configuring CompressorLevelDetector")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing CompressorLevelDetector: {exc}") from exc
        finally:
            pass

    def __m_ensure_scratch(self, count: int) -> bool:
        """Grow work buffer only if count exceeds current capacity."""
        try:
            if count <= self.__m_work_f64.shape[0]:
                return True
            self.__m_work_f64 = ScratchBuffer.s_Ensure(
                self.__m_work_f64, max(count, self.__m_capacity), fill=DspConstants.ZERO
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(
        self,
        sample_rate: int,
        mode: CompressorDetectMode,
        rms_window_ms: float,
    ) -> bool:
        """Update downward RMS/Peak and upward 28 ms RMS one-pole filter coefficients."""
        try:
            if sample_rate <= 0:
                return False
            self.__m_mode = mode
            window_ms = max(
                CompressorConstants.MIN_RMS_WINDOW_MS,
                min(CompressorConstants.MAX_RMS_WINDOW_MS, float(rms_window_ms)),
            )
            a_down = DspUnitConverter.s_TimeMsToCoeff(window_ms, sample_rate)
            self.__m_b_down = np.array([DspConstants.UNITY - a_down], dtype=np.float64)
            self.__m_a_down = np.array([DspConstants.UNITY, -a_down], dtype=np.float64)

            a_up = DspUnitConverter.s_TimeMsToCoeff(
                CompressorConstants.UPWARD_RMS_WINDOW_MS, sample_rate
            )
            self.__m_b_up = np.array([DspConstants.UNITY - a_up], dtype=np.float64)
            self.__m_a_up = np.array([DspConstants.UNITY, -a_up], dtype=np.float64)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_detect_downward_db_into(
        self, sidechain: np.ndarray, out_db: np.ndarray, count: int
    ) -> int:
        """Compute per-sample downward level (dBFS) into out_db[:count] via RMS or Peak."""
        try:
            if count <= 0:
                return 0
            if not self.__m_ensure_scratch(count):
                return 0
            work = self.__m_work_f64[:count]
            np.copyto(work, sidechain[:count], casting="unsafe")
            np.square(work, out=work)
            # Fed in Peak mode too, so that going back to RMS does not bring back old energy.
            power, final_state = signal.lfilter(
                self.__m_b_down, self.__m_a_down, work, zi=self.__m_zi_down
            )
            self.__m_zi_down[:] = final_state
            if self.__m_mode == CompressorDetectMode.PEAK:
                np.copyto(work, sidechain[:count], casting="unsafe")
                if not DspUnitConverter.s_AmpToDbInto(
                    work,
                    out_db[:count],
                    DspPrimitiveConstants.EPSILON,
                    CompressorConstants.LEVEL_FLOOR_DB,
                    CompressorConstants.LEVEL_CEIL_DB,
                ):
                    raise RuntimeError("peak level conversion failed")
                return count
            if not DspUnitConverter.s_PowerToDbInto(
                power,
                power,
                DspPrimitiveConstants.EPSILON,
                CompressorConstants.LEVEL_FLOOR_DB,
                CompressorConstants.LEVEL_CEIL_DB,
            ):
                raise RuntimeError("RMS level conversion failed")
            np.copyto(out_db[:count], power, casting="unsafe")
            return count
        except Exception as exc:
            raise RuntimeError(f"CompressorLevelDetector downward failed: {exc}") from exc
        finally:
            pass

    def m_detect_upward_rms_db_into(
        self, sidechain: np.ndarray, out_db: np.ndarray, count: int
    ) -> int:
        """Compute independent 28 ms slow-RMS level (dBFS) into out_db[:count]."""
        try:
            if count <= 0:
                return 0
            if not self.__m_ensure_scratch(count):
                return 0
            work = self.__m_work_f64[:count]
            np.copyto(work, sidechain[:count], casting="unsafe")
            np.square(work, out=work)
            power, final_state = signal.lfilter(
                self.__m_b_up, self.__m_a_up, work, zi=self.__m_zi_up
            )
            self.__m_zi_up[:] = final_state
            if not DspUnitConverter.s_PowerToDbInto(
                power,
                power,
                DspPrimitiveConstants.EPSILON,
                CompressorConstants.LEVEL_FLOOR_DB,
                CompressorConstants.LEVEL_CEIL_DB,
            ):
                raise RuntimeError("RMS level conversion failed")
            np.copyto(out_db[:count], power, casting="unsafe")
            return count
        except Exception as exc:
            raise RuntimeError(f"CompressorLevelDetector upward failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero out downward and upward IIR RMS energy states."""
        try:
            self.__m_zi_down.fill(DspConstants.ZERO)
            self.__m_zi_up.fill(DspConstants.ZERO)
            return True
        except Exception:
            return False
        finally:
            pass

