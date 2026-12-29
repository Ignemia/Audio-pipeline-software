"""Smoothed ceiling with a hard safety limit and hit counters."""

import numpy as np

from src.dsp_core import ServiceResult
from src.dsp_math import (
    DspConstants,
    DspUnitConverter,
    DspValueValidator,
    ScratchBuffer,
)
from src.dsp_output_controls.i_level_stage import ILevelStage
from src.dsp_output_controls.level_stage_constants import LevelStageConstants
from src.dsp_output_controls.smoothed_level_target import SmoothedLevelTarget


class CeilingCap(ILevelStage):
    """Clamps audio to a smoothed ceiling bounded by the safety limit."""

    def __init__(
        self, sample_rate: int, default_smooth_ms: float, invalid_cap_message: str
    ) -> None:
        """Initialize smoothed ceiling cap stage."""
        try:
            self.__m_invalid_cap_message: str = invalid_cap_message
            self.__m_cap_db: float = LevelStageConstants.DEFAULT_CAP_DB
            self.__m_clipped_total: int = 0
            self.__m_last_clip_hits: int = 0
            self.__m_last_cap_hits: int = 0
            self.__m_level: SmoothedLevelTarget = SmoothedLevelTarget(
                sample_rate, LevelStageConstants.SAFETY_LIMIT, default_smooth_ms
            )
            capacity = LevelStageConstants.INITIAL_RAMP_CAPACITY
            self.__m_cap_ramp: np.ndarray = np.ones(capacity, dtype=np.float32)
            self.__m_floor_ramp: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.__m_abs_scratch: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.__m_hit_mask: np.ndarray = np.zeros(capacity, dtype=np.bool_)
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
            return self.__m_level.m_configure(sample_rate, self.__m_target())
        except Exception:
            return False
        finally:
            pass

    def m_restore_defaults(self) -> bool:
        """Return to default ceiling/smoothing, clear counters, snap to safety limit."""
        try:
            self.__m_cap_db = LevelStageConstants.DEFAULT_CAP_DB
            self.__m_clipped_total = 0
            self.__m_last_clip_hits = 0
            self.__m_last_cap_hits = 0
            return self.__m_level.m_restore_defaults(LevelStageConstants.SAFETY_LIMIT)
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
            if not self.__m_level.m_set_target(self.__m_target()):
                return ServiceResult.s_Err(LevelStageConstants.MSG_APPLY_FAILED)
            return ServiceResult.s_Ok(cap_db)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_smooth_ms(self, smooth_ms: float) -> bool:
        """Apply a smoothing time; False leaves the one in force."""
        try:
            return self.__m_level.m_set_smooth_ms(smooth_ms).m_is_ok()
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
            return self.__m_level.m_reset(self.__m_target())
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
            self.__m_floor_ramp = ScratchBuffer.s_Ensure(self.__m_floor_ramp, sample_count)
            self.__m_abs_scratch = ScratchBuffer.s_Ensure(self.__m_abs_scratch, sample_count)
            self.__m_hit_mask = ScratchBuffer.s_Ensure(self.__m_hit_mask, sample_count)
            block = audio_buffer[:sample_count]
            cap_ramp = self.__m_cap_ramp[:sample_count]
            floor_ramp = self.__m_floor_ramp[:sample_count]
            level = self.__m_abs_scratch[:sample_count]
            hits = self.__m_hit_mask[:sample_count]
            self.__m_level.m_fill_ramp(self.__m_cap_ramp, sample_count)
            np.minimum(cap_ramp, np.float32(LevelStageConstants.SAFETY_LIMIT), out=cap_ramp)
            np.negative(cap_ramp, out=floor_ramp)
            np.abs(block, out=level)
            np.greater(level, LevelStageConstants.SAFETY_LIMIT, out=hits)
            self.__m_last_clip_hits = int(np.count_nonzero(hits))
            np.greater(level, cap_ramp, out=hits)
            self.__m_last_cap_hits = int(np.count_nonzero(hits))
            self.__m_clipped_total += self.__m_last_clip_hits
            np.clip(block, floor_ramp, cap_ramp, out=block)
            return True
        except Exception as exc:
            raise RuntimeError("CeilingCap could not process the block") from exc
        finally:
            pass
