"""Smoothed dB gain with polarity."""

import numpy as np

from src.dsp_core import ServiceResult
from src.dsp_math import (
    DspConstants,
    DspUnitConverter,
    DspValueValidator,
    ParameterSmoother,
    ScratchBuffer,
)
from src.dsp_output_controls.gain_stage_config import GainStageConfig
from src.dsp_output_controls.i_level_stage import ILevelStage
from src.dsp_output_controls.level_stage_constants import LevelStageConstants


class GainStage(ILevelStage):
    """Zipper-free gain ramp toward sign * 10^(gain_dB/20); 0 ms means instant."""

    def __init__(self, sample_rate: int, config: GainStageConfig) -> None:
        """Initialize gain stage smoother and scratch ramp."""
        try:
            self.__m_config: GainStageConfig = config
            self.__m_sample_rate: int = sample_rate
            self.__m_gain_db: float = LevelStageConstants.DEFAULT_GAIN_DB
            self.__m_invert: bool = False
            self.__m_smooth_ms: float = config.m_default_smooth_ms
            self.__m_has_processed: bool = False
            self.__m_smoother: ParameterSmoother = ParameterSmoother(
                initial_value=DspConstants.UNITY,
                sample_rate=sample_rate,
                smooth_ms=self.__m_smooth_ms,
            )
            self.__m_ramp: np.ndarray = np.ones(
                LevelStageConstants.INITIAL_RAMP_CAPACITY, dtype=np.float32
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize GainStage") from exc
        finally:
            pass

    def __m_effective_target(self) -> float:
        """Compute signed linear target gain."""
        try:
            sign = (
                LevelStageConstants.PHASE_INVERTED
                if self.__m_invert
                else LevelStageConstants.PHASE_NORMAL
            )
            return sign * DspUnitConverter.s_DbToLinear(self.__m_gain_db)
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Reconfigure smoother coefficients and snap to current target."""
        try:
            self.__m_sample_rate = sample_rate
            self.__m_smoother.m_configure(
                sample_rate=sample_rate, smooth_ms=self.__m_smooth_ms
            )
            self.__m_smoother.m_reset(self.__m_effective_target())
            return True
        except Exception:
            return False
        finally:
            pass

    def m_restore_defaults(self) -> bool:
        """Return to 0 dB, normal polarity, default smoothing, and snap to unity."""
        try:
            self.__m_gain_db = LevelStageConstants.DEFAULT_GAIN_DB
            self.__m_invert = False
            self.__m_smooth_ms = self.__m_config.m_default_smooth_ms
            self.__m_has_processed = False
            self.__m_smoother.m_configure(
                sample_rate=self.__m_sample_rate, smooth_ms=self.__m_smooth_ms
            )
            self.__m_smoother.m_reset(DspConstants.UNITY)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_validate_gain_db(self, value: object) -> ServiceResult[float]:
        """Side-effect-free gain check; return the parsed dB value."""
        try:
            return DspValueValidator.s_ParseFiniteFloat(
                value,
                self.__m_config.m_min_db,
                self.__m_config.m_max_db,
                self.__m_config.m_invalid_gain_message,
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_gain_db(self, value: object) -> ServiceResult[float]:
        """Validate and apply gain in dB; return parsed value."""
        try:
            parsed = self.m_validate_gain_db(value)
            numeric = parsed.m_get_data()
            if parsed.m_is_err() or numeric is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code()
                )
            self.__m_gain_db = numeric
            self.__m_smoother.m_set_target(
                self.__m_effective_target(), immediate=not self.__m_has_processed
            )
            return ServiceResult.s_Ok(numeric)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_invert(self, flag: bool) -> bool:
        """Apply polarity inversion."""
        try:
            self.__m_invert = flag
            self.__m_smoother.m_set_target(
                self.__m_effective_target(), immediate=not self.__m_has_processed
            )
            return True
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
                self.__m_config.m_max_smooth_ms,
                self.__m_config.m_invalid_smooth_message,
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_smooth_ms(self, value: object) -> ServiceResult[float]:
        """Validate and apply smoothing time constant; return parsed value."""
        try:
            parsed = self.m_validate_smooth_ms(value)
            ms_val = parsed.m_get_data()
            if parsed.m_is_err() or ms_val is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code()
                )
            self.__m_smooth_ms = ms_val
            self.__m_smoother.m_configure(sample_rate=self.__m_sample_rate, smooth_ms=ms_val)
            return ServiceResult.s_Ok(ms_val)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_get_gain_db(self) -> float:
        """Return configured gain in dB."""
        try:
            return self.__m_gain_db
        except Exception:
            return LevelStageConstants.DEFAULT_GAIN_DB
        finally:
            pass

    def m_get_invert(self) -> bool:
        """Return True when polarity is inverted."""
        try:
            return self.__m_invert
        except Exception:
            return False
        finally:
            pass

    def m_has_processed_block(self) -> bool:
        """Return True once at least one block has been processed since reset."""
        try:
            return self.__m_has_processed
        except Exception:
            return False
        finally:
            pass

    def m_get_current_linear(self) -> float:
        """Return the smoother's current linear gain."""
        try:
            return self.__m_smoother.m_get_current()
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    def m_get_smooth_ms(self) -> float:
        """Return smoothing time constant in ms."""
        try:
            return self.__m_smooth_ms
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_is_identity(self) -> bool:
        """Return True when stage leaves audio unchanged (0 dB, normal polarity)."""
        try:
            return (
                self.__m_gain_db == LevelStageConstants.DEFAULT_GAIN_DB
                and not self.__m_invert
            )
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Snap smoother to target and clear first-block flag."""
        try:
            self.__m_smoother.m_reset(self.__m_effective_target())
            self.__m_has_processed = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process_inplace(self, buf: np.ndarray, n: int) -> bool:
        """Multiply buf[:n] by the smoothed gain ramp."""
        try:
            if buf is None or n <= 0:
                return n == 0
            self.__m_ramp = ScratchBuffer.s_Ensure(self.__m_ramp, n, DspConstants.UNITY)
            self.__m_smoother.m_fill_ramp(self.__m_ramp, n)
            np.multiply(buf[:n], self.__m_ramp[:n], out=buf[:n])
            self.__m_has_processed = True
            return True
        except Exception:
            return False
        finally:
            pass
