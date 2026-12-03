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
from src.dsp_output_controls.constants import LevelStageConstants
from src.dsp_output_controls.level_stage import ILevelStage


class GainStageConfig:
    """Bounds, default smoothing, and error messages for one GainStage."""

    def __init__(
        self,
        min_db: float,
        max_db: float,
        default_smooth_ms: float,
        max_smooth_ms: float,
        invalid_gain_message: str,
        invalid_smooth_message: str,
    ) -> None:
        self.min_db: float = min_db
        self.max_db: float = max_db
        self.default_smooth_ms: float = default_smooth_ms
        self.max_smooth_ms: float = max_smooth_ms
        self.invalid_gain_message: str = invalid_gain_message
        self.invalid_smooth_message: str = invalid_smooth_message


class GainStage(ILevelStage):
    """Zipper-free gain ramp toward sign * 10^(gain_dB/20); smoothing 0 ms means instant."""

    def __init__(self, sample_rate: int, config: GainStageConfig) -> None:
        self._config: GainStageConfig = config
        self._sample_rate: int = sample_rate
        self._gain_db: float = LevelStageConstants.DEFAULT_GAIN_DB
        self._invert: bool = False
        self._smooth_ms: float = config.default_smooth_ms
        self._has_processed: bool = False
        self._smoother: ParameterSmoother = ParameterSmoother(
            initial_value=DspConstants.UNITY,
            sample_rate=sample_rate,
            smooth_ms=self._smooth_ms,
        )
        self._ramp: np.ndarray = np.ones(
            LevelStageConstants.INITIAL_RAMP_CAPACITY, dtype=np.float32
        )

    def _effective_target(self) -> float:
        sign = (
            LevelStageConstants.PHASE_INVERTED if self._invert else LevelStageConstants.PHASE_NORMAL
        )
        return sign * DspUnitConverter.db_to_linear(self._gain_db)

    def configure(self, sample_rate: int) -> bool:
        """Reconfigure smoother coefficients and snap to the current target."""
        self._sample_rate = sample_rate
        self._smoother.configure(sample_rate=sample_rate, smooth_ms=self._smooth_ms)
        self._smoother.reset(self._effective_target())
        return True

    def restore_defaults(self) -> bool:
        """Return to 0 dB, normal polarity, default smoothing, and snap the smoother to unity."""
        self._gain_db = LevelStageConstants.DEFAULT_GAIN_DB
        self._invert = False
        self._smooth_ms = self._config.default_smooth_ms
        self._has_processed = False
        self._smoother.configure(sample_rate=self._sample_rate, smooth_ms=self._smooth_ms)
        self._smoother.reset(DspConstants.UNITY)
        return True

    def set_gain_db(self, value: object) -> ServiceResult[float]:
        """Validate and apply the gain in dB; returns the parsed value."""
        parsed = DspValueValidator.parse_finite_float(
            value,
            self._config.min_db,
            self._config.max_db,
            self._config.invalid_gain_message,
        )
        numeric = parsed.get_data()
        if parsed.is_err() or numeric is None:
            return ServiceResult.err(parsed.get_message(), code=parsed.get_code())
        self._gain_db = numeric
        self._smoother.set_target(self._effective_target(), immediate=not self._has_processed)
        return ServiceResult.ok(numeric)

    def set_invert(self, flag: bool) -> bool:
        """Apply polarity inversion."""
        self._invert = flag
        self._smoother.set_target(self._effective_target(), immediate=not self._has_processed)
        return True

    def set_smooth_ms(self, value: object) -> ServiceResult[float]:
        """Validate and apply the smoothing time constant; returns the parsed value."""
        parsed = DspValueValidator.parse_finite_float(
            value,
            DspConstants.ZERO,
            self._config.max_smooth_ms,
            self._config.invalid_smooth_message,
        )
        ms_val = parsed.get_data()
        if parsed.is_err() or ms_val is None:
            return ServiceResult.err(parsed.get_message(), code=parsed.get_code())
        self._smooth_ms = ms_val
        self._smoother.configure(sample_rate=self._sample_rate, smooth_ms=ms_val)
        return ServiceResult.ok(ms_val)

    def get_gain_db(self) -> float:
        """Return the configured gain in dB."""
        return self._gain_db

    def get_invert(self) -> bool:
        """Return True when polarity is inverted."""
        return self._invert

    def has_processed_block(self) -> bool:
        """Return True once at least one block has been processed since the last reset."""
        return self._has_processed

    def get_current_linear(self) -> float:
        """Return the smoother's current linear gain."""
        return self._smoother.get_current()

    def get_smooth_ms(self) -> float:
        """Return the smoothing time constant in ms."""
        return self._smooth_ms

    def is_identity(self) -> bool:
        """Return True when the stage would leave audio unchanged (0 dB, normal polarity)."""
        return self._gain_db == LevelStageConstants.DEFAULT_GAIN_DB and not self._invert

    def reset(self) -> bool:
        """Snap the smoother to the target and clear the first-block flag."""
        self._smoother.reset(self._effective_target())
        self._has_processed = False
        return True

    def process_inplace(self, buf: np.ndarray, n: int) -> bool:
        """Multiply buf[:n] by the smoothed gain ramp."""
        self._ramp = ScratchBuffer.ensure(self._ramp, n, DspConstants.UNITY)
        self._smoother.fill_ramp(self._ramp, n)
        np.multiply(buf[:n], self._ramp[:n], out=buf[:n])
        self._has_processed = True
        return True
