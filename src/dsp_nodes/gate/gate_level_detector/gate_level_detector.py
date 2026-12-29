"""Peak-following and one-pole exponential RMS sidechain level detector."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    LevelDetectMode,
    OnePoleRmsFollower,
    PeakLevelFollower,
    ScratchBuffer,
)
from src.dsp_nodes.gate.gate_constants import GateConstants


class GateLevelDetector:
    """Peak-following and one-pole exponential RMS sidechain level detector.

    The peak level falls as slowly as the RMS level does, so that a zero crossing of the wave is
    not taken for the end of the sound.
    """

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        mode: LevelDetectMode = LevelDetectMode.RMS,
        rms_window_ms: float = GateConstants.DEFAULT_RMS_WINDOW_MS,
    ) -> None:
        """Initialize both detectors and the scratch buffer."""
        try:
            self.__m_mode: LevelDetectMode = mode
            self.__m_rms: OnePoleRmsFollower = OnePoleRmsFollower(
                GateConstants.INITIAL_SCRATCH_CAPACITY
            )
            self.__m_peak: PeakLevelFollower = PeakLevelFollower(
                GateConstants.INITIAL_SCRATCH_CAPACITY, DspBaseConstants.SILENCE_DBFS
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
            self.__m_work_f32 = ScratchBuffer.s_Ensure(self.__m_work_f32, count)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(
        self,
        sample_rate: int,
        mode: LevelDetectMode,
        rms_window_ms: float = GateConstants.DEFAULT_RMS_WINDOW_MS,
    ) -> bool:
        """Configure sample rate, detector mode, RMS averaging and the fall of the peak level."""
        try:
            rate_hz = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            win_ms = max(DspConstants.ZERO, float(rms_window_ms))
            self.__m_mode = mode
            return self.__m_rms.m_configure(win_ms, rate_hz) and self.__m_peak.m_configure(
                GateConstants.PEAK_FALL_DB_PER_S, rate_hz
            )
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget the levels of earlier blocks."""
        try:
            return self.__m_rms.m_reset() and self.__m_peak.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_follow_only(self, samples: np.ndarray, count: int) -> bool:
        """Take a block into the RMS power without working out its levels."""
        try:
            if count > 0:
                self.__m_rms.m_follow(samples[:count])
            return True
        except Exception as exc:
            raise RuntimeError(f"GateLevelDetector could not follow a block: {exc}") from exc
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
                return DspBaseConstants.SILENCE_DBFS

            if not self.__m_ensure_capacity(count):
                raise RuntimeError("scratch buffers cannot be grown")
            src_view = samples[:count]
            out_view = out_db[:count]
            # Fed in Peak mode too, so that going back to RMS does not bring back old energy.
            power = self.__m_rms.m_follow(src_view)

            if self.__m_mode == LevelDetectMode.PEAK:
                work = self.__m_work_f32[:count]
                np.copyto(work, src_view, casting="unsafe")
                DspUnitConverter.s_AmpToDbInto(
                    work,
                    out_view,
                    DspPrimitiveConstants.EPSILON,
                    DspBaseConstants.SILENCE_DBFS,
                    DspConstants.ZERO,
                )
                self.__m_peak.m_follow(out_view)
                return float(np.max(out_view))

            DspUnitConverter.s_PowerToDbInto(
                power,
                power,
                GateConstants.POWER_EPSILON,
                DspBaseConstants.SILENCE_DBFS,
                DspConstants.ZERO,
            )
            np.copyto(out_view, power, casting="unsafe")
            self.__m_peak.m_hold_level(float(out_view[count - 1]))  # a switch to Peak goes on here
            return float(np.max(out_view))
        except Exception as exc:
            raise RuntimeError(f"GateLevelDetector detection failed: {exc}") from exc
        finally:
            pass

