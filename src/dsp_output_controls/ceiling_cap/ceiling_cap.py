"""Smoothed ceiling with a hard safety limit and hit counters."""

import numpy as np

from src.dsp_core import ServiceResult
from src.dsp_math import (
    DspConstants,
    DspUnitConverter,
    DspValueValidator,
    ParameterSmoother,
    ScratchBuffer,
)
from src.dsp_output_controls.i_level_stage import ILevelStage
from src.dsp_output_controls.level_stage_constants import LevelStageConstants


class CeilingCap(ILevelStage):
    """Clamps audio to a smoothed ceiling bounded by the safety limit."""

    def __init__(
        self, sample_rate: int, default_smooth_ms: float, invalid_cap_message: str
    ) -> None:
        """Initialize smoothed ceiling cap stage."""
        try:
            self.__m_sample_rate: int = sample_rate
            self.__m_default_smooth_ms: float = default_smooth_ms
            self.__m_smooth_ms: float = default_smooth_ms
            self.__m_invalid_cap_message: str = invalid_cap_message
            self.__m_cap_db: float = LevelStageConstants.DEFAULT_CAP_DB
            self.__m_has_processed: bool = False
            self.__m_clipped_total: int = 0
            self.__m_last_clip_hits: int = 0
            self.__m_last_cap_hits: int = 0
            self.__m_smoother: ParameterSmoother = ParameterSmoother(
                initial_value=LevelStageConstants.SAFETY_LIMIT,
                sample_rate=sample_rate,
                smooth_ms=default_smooth_ms,
            )
            capacity = LevelStageConstants.INITIAL_RAMP_CAPACITY
            self.__m_cap_ramp: np.ndarray = np.ones(capacity, dtype=np.float32)
            self.__m_abs_scratch: np.ndarray = np.zeros(capacity, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize CeilingCap") from exc
        finally:
            pass

    def __m_target(self) -> float:
        """Return linear ceiling target bounded by safety limit."""
        try:
            return min(
                LevelStageConstants.SAFETY_LIMIT,
                DspUnitConverter.s_DbToLinear(self.__m_cap_db),
            )
        except Exception:
            return LevelStageConstants.SAFETY_LIMIT
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Reconfigure smoother coefficients and snap to current ceiling."""
        try:
            self.__m_sample_rate = sample_rate
            self.__m_smoother.m_configure(
                sample_rate=sample_rate, smooth_ms=self.__m_smooth_ms
            )
            self.__m_smoother.m_reset(self.__m_target())
            return True
        except Exception:
            return False
        finally:
            pass

    def m_restore_defaults(self) -> bool:
        """Return to default ceiling/smoothing, clear counters, snap to safety limit."""
        try:
            self.__m_cap_db = LevelStageConstants.DEFAULT_CAP_DB
            self.__m_smooth_ms = self.__m_default_smooth_ms
            self.__m_clipped_total = 0
            self.__m_last_clip_hits = 0
            self.__m_last_cap_hits = 0
            self.__m_has_processed = False
            self.__m_smoother.m_configure(
                sample_rate=self.__m_sample_rate, smooth_ms=self.__m_smooth_ms
            )
            self.__m_smoother.m_reset(LevelStageConstants.SAFETY_LIMIT)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_validate_cap_db(self, value: object) -> ServiceResult[float]:
        """Side-effect-free ceiling check; return the parsed dBFS value."""
        try:
            return DspValueValidator.s_ParseFiniteFloat(
                value,
                LevelStageConstants.MIN_CAP_DB,
                LevelStageConstants.MAX_CAP_DB,
                self.__m_invalid_cap_message,
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_cap_db(self, value: object) -> ServiceResult[float]:
        """Validate and apply ceiling in dBFS; return parsed value."""
        try:
            parsed = self.m_validate_cap_db(value)
            cap_db = parsed.m_get_data()
            if parsed.m_is_err() or cap_db is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code()
                )
            self.__m_cap_db = cap_db
            self.__m_smoother.m_set_target(
                self.__m_target(), immediate=not self.__m_has_processed
            )
            return ServiceResult.s_Ok(cap_db)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_smooth_ms(self, smooth_ms: float) -> bool:
        """Apply validated smoothing time constant."""
        try:
            self.__m_smooth_ms = smooth_ms
            self.__m_smoother.m_configure(sample_rate=self.__m_sample_rate, smooth_ms=smooth_ms)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_cap_db(self) -> float:
        """Return configured ceiling in dBFS."""
        try:
            return self.__m_cap_db
        except Exception:
            return LevelStageConstants.DEFAULT_CAP_DB
        finally:
            pass

    def m_get_last_clip_hits(self) -> int:
        """Samples over safety limit in the last block."""
        try:
            return self.__m_last_clip_hits
        except Exception:
            return 0
        finally:
            pass

    def m_get_last_cap_hits(self) -> int:
        """Samples over smoothed cap in the last block."""
        try:
            return self.__m_last_cap_hits
        except Exception:
            return 0
        finally:
            pass

    def m_get_total_clipped(self) -> int:
        """Cumulative samples over safety limit since last reset."""
        try:
            return self.__m_clipped_total
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Snap to ceiling, clear counters and first-block flag."""
        try:
            self.__m_clipped_total = 0
            self.__m_last_clip_hits = 0
            self.__m_last_cap_hits = 0
            self.__m_has_processed = False
            self.__m_smoother.m_reset(self.__m_target())
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process_inplace(self, audio_buffer: np.ndarray, sample_count: int) -> bool:
        """Count limit and cap hits, then clip audio_buffer[:sample_count] to smoothed ceiling."""
        try:
            if audio_buffer is None or sample_count <= 0:
                return sample_count == 0
            self.__m_cap_ramp = ScratchBuffer.s_Ensure(
                self.__m_cap_ramp, sample_count, DspConstants.UNITY
            )
            self.__m_abs_scratch = ScratchBuffer.s_Ensure(self.__m_abs_scratch, sample_count)
            self.__m_smoother.m_fill_ramp(self.__m_cap_ramp, sample_count)
            np.minimum(
                self.__m_cap_ramp[:sample_count],
                np.float32(LevelStageConstants.SAFETY_LIMIT),
                out=self.__m_cap_ramp[:sample_count],
            )
            np.abs(audio_buffer[:sample_count], out=self.__m_abs_scratch[:sample_count])
            self.__m_last_clip_hits = int(
                np.count_nonzero(
                    self.__m_abs_scratch[:sample_count] > LevelStageConstants.SAFETY_LIMIT
                )
            )
            self.__m_last_cap_hits = int(
                np.count_nonzero(
                    self.__m_abs_scratch[:sample_count] > self.__m_cap_ramp[:sample_count]
                )
            )
            self.__m_clipped_total += self.__m_last_clip_hits
            cap_ramp = self.__m_cap_ramp[:sample_count]
            block = audio_buffer[:sample_count]
            np.clip(block, -cap_ramp, cap_ramp, out=block)
            self.__m_has_processed = True
            return True
        except Exception:
            return False
        finally:
            pass
