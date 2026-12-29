"""Causal IIR RMS / Peak downward detector and independent 28 ms slow-RMS upward detector."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    DspPrimitiveConstants,
    DspUnitConverter,
    OnePoleRmsFollower,
)
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.enums import CompressorDetectMode


class CompressorLevelDetector:
    """RMS/Peak downward detector paired with 28 ms slow-RMS upward detector."""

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
            self.__m_down: OnePoleRmsFollower = OnePoleRmsFollower(max(1, capacity), np.float64)
            self.__m_up: OnePoleRmsFollower = OnePoleRmsFollower(max(1, capacity), np.float64)
            if not self.m_configure(
                sample_rate=sample_rate, mode=mode, rms_window_ms=rms_window_ms
            ):
                raise RuntimeError("Failed configuring CompressorLevelDetector")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing CompressorLevelDetector: {exc}") from exc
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
            return self.__m_down.m_configure(window_ms, sample_rate) and self.__m_up.m_configure(
                CompressorConstants.UPWARD_RMS_WINDOW_MS, sample_rate
            )
        except Exception:
            return False
        finally:
            pass

    def __m_power_to_db(self, power: np.ndarray, out_db: np.ndarray) -> bool:
        """Write a smoothed power to out_db in dBFS; power is used as work space."""
        try:
            if not DspUnitConverter.s_PowerToDbInto(
                power,
                power,
                DspPrimitiveConstants.EPSILON,
                CompressorConstants.LEVEL_FLOOR_DB,
                CompressorConstants.LEVEL_CEIL_DB,
            ):
                raise RuntimeError("power was not converted")
            np.copyto(out_db, power, casting="unsafe")
            return True
        except Exception as exc:
            raise RuntimeError("RMS level conversion failed") from exc
        finally:
            pass

    def m_detect_downward_db_into(
        self, sidechain: np.ndarray, out_db: np.ndarray, count: int
    ) -> int:
        """Compute per-sample downward level (dBFS) into out_db[:count] via RMS or Peak."""
        try:
            if count <= 0:
                return 0
            # Fed in Peak mode too, so that going back to RMS does not bring back old energy.
            power = self.__m_down.m_follow(sidechain[:count])
            if self.__m_mode == CompressorDetectMode.PEAK:
                if not DspUnitConverter.s_AmpToDbInto(
                    sidechain[:count],
                    out_db[:count],
                    DspPrimitiveConstants.EPSILON,
                    CompressorConstants.LEVEL_FLOOR_DB,
                    CompressorConstants.LEVEL_CEIL_DB,
                ):
                    raise RuntimeError("peak level conversion failed")
                return count
            self.__m_power_to_db(power, out_db[:count])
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
            self.__m_power_to_db(self.__m_up.m_follow(sidechain[:count]), out_db[:count])
            return count
        except Exception as exc:
            raise RuntimeError(f"CompressorLevelDetector upward failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero out downward and upward IIR RMS energy states."""
        try:
            return self.__m_down.m_reset() and self.__m_up.m_reset()
        except Exception:
            return False
        finally:
            pass

