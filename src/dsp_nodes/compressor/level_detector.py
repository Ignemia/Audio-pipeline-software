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
from src.dsp_nodes.compressor.constants import CompressorConstants
from src.dsp_nodes.compressor.modes import CompressorDetectMode


class CompressorLevelDetector:
    """C-speed lfilter RMS/Peak downward detector paired with 28 ms slow-RMS upward detector."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        mode: CompressorDetectMode = CompressorDetectMode.RMS,
        rms_window_ms: float = CompressorConstants.DEFAULT_RMS_WINDOW_MS,
        capacity: int = CompressorConstants.INITIAL_SCRATCH_CAPACITY,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._mode: CompressorDetectMode = mode
        self._rms_window_ms: float = rms_window_ms
        self._capacity: int = max(1, capacity)
        self._b_down: np.ndarray = np.ones(1, dtype=np.float64)
        self._a_down: np.ndarray = np.array(
            [DspConstants.UNITY, DspConstants.ZERO], dtype=np.float64
        )
        self._zi_down: np.ndarray = np.zeros(1, dtype=np.float64)
        self._b_up: np.ndarray = np.ones(1, dtype=np.float64)
        self._a_up: np.ndarray = np.array(
            [DspConstants.UNITY, DspConstants.ZERO], dtype=np.float64
        )
        self._zi_up: np.ndarray = np.zeros(1, dtype=np.float64)
        self._work_f64: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self.configure(sample_rate=sample_rate, mode=mode, rms_window_ms=rms_window_ms)

    def _ensure_scratch(self, count: int) -> bool:
        if count <= self._work_f64.shape[0]:
            return True
        self._work_f64 = ScratchBuffer.ensure(
            self._work_f64, max(count, self._capacity), fill=DspConstants.ZERO
        )
        return True

    def configure(
        self,
        sample_rate: int,
        mode: CompressorDetectMode,
        rms_window_ms: float,
    ) -> bool:
        """Update downward RMS/Peak and upward 28 ms RMS one-pole filter coefficients."""
        if sample_rate <= 0:
            return False
        self._sample_rate = sample_rate
        self._mode = mode
        self._rms_window_ms = max(
            CompressorConstants.MIN_RMS_WINDOW_MS,
            min(CompressorConstants.MAX_RMS_WINDOW_MS, float(rms_window_ms)),
        )
        a_down = DspUnitConverter.time_ms_to_coeff(self._rms_window_ms, sample_rate)
        self._b_down = np.array([DspConstants.UNITY - a_down], dtype=np.float64)
        self._a_down = np.array([DspConstants.UNITY, -a_down], dtype=np.float64)

        a_up = DspUnitConverter.time_ms_to_coeff(
            CompressorConstants.UPWARD_RMS_WINDOW_MS, sample_rate
        )
        self._b_up = np.array([DspConstants.UNITY - a_up], dtype=np.float64)
        self._a_up = np.array([DspConstants.UNITY, -a_up], dtype=np.float64)
        return True

    def detect_downward_db_into(self, sc: np.ndarray, out_db: np.ndarray, count: int) -> int:
        """Compute per-sample downward level (dBFS) into out_db[:count] via RMS or Peak."""
        if count <= 0:
            return 0
        self._ensure_scratch(count)
        work = self._work_f64[:count]
        np.copyto(work, sc[:count], casting="unsafe")
        if self._mode == CompressorDetectMode.PEAK:
            DspUnitConverter.amp_to_db_into(
                work,
                out_db[:count],
                DspPrimitiveConstants.EPSILON,
                CompressorConstants.LEVEL_FLOOR_DB,
                CompressorConstants.LEVEL_CEIL_DB,
            )
            return count
        np.square(work, out=work)
        pwr, zf = signal.lfilter(self._b_down, self._a_down, work, zi=self._zi_down)
        self._zi_down[:] = zf
        DspUnitConverter.power_to_db_into(
            pwr,
            DspPrimitiveConstants.EPSILON,
            CompressorConstants.LEVEL_FLOOR_DB,
            CompressorConstants.LEVEL_CEIL_DB,
        )
        np.copyto(out_db[:count], pwr, casting="unsafe")
        return count

    def detect_upward_rms_db_into(self, sc: np.ndarray, out_db: np.ndarray, count: int) -> int:
        """Compute independent 28 ms slow-RMS level (dBFS) into out_db[:count] for upward lift."""
        if count <= 0:
            return 0
        self._ensure_scratch(count)
        work = self._work_f64[:count]
        np.copyto(work, sc[:count], casting="unsafe")
        np.square(work, out=work)
        pwr, zf = signal.lfilter(self._b_up, self._a_up, work, zi=self._zi_up)
        self._zi_up[:] = zf
        DspUnitConverter.power_to_db_into(
            pwr,
            DspPrimitiveConstants.EPSILON,
            CompressorConstants.LEVEL_FLOOR_DB,
            CompressorConstants.LEVEL_CEIL_DB,
        )
        np.copyto(out_db[:count], pwr, casting="unsafe")
        return count

    def reset(self) -> bool:
        """Zero out downward and upward IIR RMS energy states."""
        self._zi_down.fill(DspConstants.ZERO)
        self._zi_up.fill(DspConstants.ZERO)
        return True
