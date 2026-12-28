"""Zero-allocation Peak and one-pole exponential RMS sidechain level detector."""

import numpy as np
from scipy import signal

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    ScratchBuffer,
)
from src.dsp_nodes.gate.enums import GateDetectMode
from src.dsp_nodes.gate.gate_constants import GateConstants


class GateLevelDetector:
    """Zero-allocation Peak and one-pole exponential RMS sidechain level detector."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        mode: GateDetectMode = GateDetectMode.RMS,
        rms_window_ms: float = GateConstants.DEFAULT_RMS_WINDOW_MS,
    ) -> None:
        """Initialize Peak/RMS level detector and scratch buffers."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_mode: GateDetectMode = mode
            self.__m_rms_window_ms: float = float(rms_window_ms)
            self.__m_last_mean_dbfs: float = DspBaseConstants.SILENCE_DBFS
            self.__m_b: np.ndarray = np.array([DspConstants.UNITY], dtype=np.float64)
            self.__m_a: np.ndarray = np.array(
                [DspConstants.UNITY, DspConstants.ZERO],
                dtype=np.float64,
            )
            self.__m_zi: np.ndarray = np.zeros(1, dtype=np.float64)
            self.__m_sq_scratch: np.ndarray = np.zeros(
                GateConstants.INITIAL_SCRATCH_CAPACITY,
                dtype=np.float64,
            )
            self.__m_work_f32: np.ndarray = np.zeros(
                GateConstants.INITIAL_SCRATCH_CAPACITY,
                dtype=np.float32,
            )
            if not self.m_configure(
                sample_rate=sample_rate,
                mode=mode,
                rms_window_ms=rms_window_ms,
            ):
                raise RuntimeError("Failed configuring GateLevelDetector")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing GateLevelDetector: {exc}") from exc
        finally:
            pass

    def __m_ensure_capacity(self, count: int) -> bool:
        """Grow pre-allocated scratch buffers only when block size exceeds capacity."""
        try:
            self.__m_sq_scratch = ScratchBuffer.s_Ensure(self.__m_sq_scratch, count)
            self.__m_work_f32 = ScratchBuffer.s_Ensure(self.__m_work_f32, count)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(
        self,
        sample_rate: int,
        mode: GateDetectMode,
        rms_window_ms: float = GateConstants.DEFAULT_RMS_WINDOW_MS,
    ) -> bool:
        """Configure sample rate, detector mode, and one-pole RMS averaging coefficients."""
        try:
            sr = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            win_ms = max(DspConstants.ZERO, float(rms_window_ms))
            self.m_sample_rate = sr
            self.__m_mode = mode
            self.__m_rms_window_ms = win_ms
            alpha = DspUnitConverter.s_TimeMsToCoeff(win_ms, sr)
            self.__m_b[0] = DspConstants.UNITY - alpha
            self.__m_a[0] = DspConstants.UNITY
            self.__m_a[1] = -alpha
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_mode(self) -> GateDetectMode:
        """Return currently configured level detection mode."""
        try:
            return self.__m_mode
        except Exception:
            return GateDetectMode.RMS
        finally:
            pass

    def m_get_last_mean_dbfs(self) -> float:
        """Return mean sidechain envelope level in dBFS from the latest processed block."""
        try:
            return self.__m_last_mean_dbfs
        except Exception:
            return DspBaseConstants.SILENCE_DBFS
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear RMS power integrator state."""
        try:
            self.__m_zi.fill(DspConstants.ZERO)
            self.__m_last_mean_dbfs = DspBaseConstants.SILENCE_DBFS
            return True
        except Exception:
            return False
        finally:
            pass

    def m_detect_dbfs_into(
        self,
        samples: np.ndarray,
        out_db: np.ndarray,
        count: int,
    ) -> float:
        """Compute per-sample level in dBFS into out_db[:count] and return block peak dBFS."""
        try:
            if count <= 0:
                self.__m_last_mean_dbfs = DspBaseConstants.SILENCE_DBFS
                return DspBaseConstants.SILENCE_DBFS

            if not self.__m_ensure_capacity(count):
                return DspBaseConstants.SILENCE_DBFS
            src_view = samples[:count]
            out_view = out_db[:count]

            if self.__m_mode == GateDetectMode.PEAK:
                work = self.__m_work_f32[:count]
                np.copyto(work, src_view, casting="unsafe")
                DspUnitConverter.s_AmpToDbInto(
                    work,
                    out_view,
                    DspPrimitiveConstants.EPSILON,
                    DspBaseConstants.SILENCE_DBFS,
                    DspConstants.ZERO,
                )
                self.__m_last_mean_dbfs = float(np.mean(out_view))
                return float(np.max(out_view))

            sq_view = self.__m_sq_scratch[:count]
            np.multiply(src_view, src_view, out=sq_view, casting="unsafe")
            power, zf = signal.lfilter(self.__m_b, self.__m_a, sq_view, zi=self.__m_zi)
            self.__m_zi[0] = float(zf[0])
            DspUnitConverter.s_PowerToDbInto(
                power,
                GateConstants.POWER_EPSILON,
                DspBaseConstants.SILENCE_DBFS,
                DspConstants.ZERO,
            )
            np.copyto(out_view, power, casting="unsafe")
            self.__m_last_mean_dbfs = float(np.mean(out_view))
            return float(np.max(out_view))
        except Exception as exc:
            raise RuntimeError(f"GateLevelDetector detection failed: {exc}") from exc
        finally:
            pass

