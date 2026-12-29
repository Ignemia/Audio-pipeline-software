"""A level setting that glides to its target once sound has run."""

import numpy as np

from src.dsp_core import ServiceResult
from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspValueValidator,
    ParameterSmoother,
    SoftStartGlide,
)
from src.dsp_output_controls.level_stage_constants import LevelStageConstants


class SmoothedLevelTarget:
    """Rate, smoothing time and first-block jump of one smoothed gain or ceiling."""

    def __init__(
        self,
        sample_rate: int,
        initial_value: float,
        default_smooth_ms: float,
        max_smooth_ms: float = DspPrimitiveConstants.MAX_SMOOTH_MS,
        invalid_smooth_message: str = LevelStageConstants.MSG_INVALID_SMOOTH,
        is_soft_start: bool = False,
    ) -> None:
        """Start at initial_value; max_smooth_ms bounds the smoothing times accepted later.

        is_soft_start: for a gain, where the kink at the start of a large step would click.
        """
        try:
            self.__m_sample_rate: int = sample_rate
            self.__m_default_smooth_ms: float = default_smooth_ms
            self.__m_smooth_ms: float = default_smooth_ms
            self.__m_max_smooth_ms: float = max_smooth_ms
            self.__m_invalid_smooth_message: str = invalid_smooth_message
            self.__m_has_processed: bool = False
            smoother_class = SoftStartGlide if is_soft_start else ParameterSmoother
            self.__m_smoother: ParameterSmoother | SoftStartGlide = smoother_class(
                initial_value=initial_value,
                sample_rate=sample_rate,
                smooth_ms=default_smooth_ms,
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize SmoothedLevelTarget") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, target: float) -> bool:
        """Take over a new sample rate and snap to target."""
        try:
            self.__m_sample_rate = sample_rate
            self.__m_smoother.m_configure(sample_rate=sample_rate, smooth_ms=self.__m_smooth_ms)
            return self.__m_smoother.m_snap_to(target)
        except Exception:
            return False
        finally:
            pass

    def m_restore_defaults(self, target: float) -> bool:
        """Return to the default smoothing time and reset to target."""
        try:
            self.__m_smooth_ms = self.__m_default_smooth_ms
            self.__m_smoother.m_configure(
                sample_rate=self.__m_sample_rate, smooth_ms=self.__m_smooth_ms
            )
            return self.m_reset(target)
        except Exception:
            return False
        finally:
            pass

    def m_reset(self, target: float) -> bool:
        """Snap to target; the next setting before a block jumps again."""
        try:
            self.__m_has_processed = False
            return self.__m_smoother.m_snap_to(target)
        except Exception:
            return False
        finally:
            pass

    def m_set_target(self, target: float) -> bool:
        """Jump to target before the first block, glide to it afterwards."""
        try:
            if not self.__m_has_processed:
                return self.__m_smoother.m_snap_to(target)
            return self.__m_smoother.m_set_target(target)
        except Exception:
            return False
        finally:
            pass

    def m_validate_smooth_ms(self, value: object) -> ServiceResult[float]:
        """Side-effect-free smoothing-time check; return the parsed ms value."""
        try:
            return DspValueValidator.s_ParseFiniteFloat(
                value,
                DspConstants.ZERO,
                self.__m_max_smooth_ms,
                self.__m_invalid_smooth_message,
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_smooth_ms(self, value: object) -> ServiceResult[float]:
        """Validate and apply the smoothing time; return the parsed value."""
        try:
            parsed = self.m_validate_smooth_ms(value)
            smooth_ms = parsed.m_get_data()
            if parsed.m_is_err() or smooth_ms is None:
                return parsed.m_as_error()
            self.__m_smooth_ms = smooth_ms
            self.__m_smoother.m_configure(sample_rate=self.__m_sample_rate, smooth_ms=smooth_ms)
            return ServiceResult.s_Ok(smooth_ms)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_get_smooth_ms(self) -> float:
        """Return the smoothing time constant in ms."""
        try:
            return self.__m_smooth_ms
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_fill_ramp(self, destination: np.ndarray, sample_count: int) -> bool:
        """Write the next sample_count values; from now on a new target glides."""
        try:
            if not self.__m_smoother.m_fill_ramp(destination, sample_count):
                return False
            self.__m_has_processed = True
            return True
        except Exception as exc:
            raise RuntimeError("The level ramp could not be written") from exc
        finally:
            pass
