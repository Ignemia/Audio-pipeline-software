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
from src.dsp_output_controls.constants import LevelStageConstants
from src.dsp_output_controls.level_stage import ILevelStage


class CeilingCap(ILevelStage):
    """Clamps audio to a smoothed ceiling bounded by the safety limit; counts samples over each
    bound.
    """

    def __init__(
        self, sample_rate: int, default_smooth_ms: float, invalid_cap_message: str
    ) -> None:
        self._sample_rate: int = sample_rate
        self._default_smooth_ms: float = default_smooth_ms
        self._smooth_ms: float = default_smooth_ms
        self._invalid_cap_message: str = invalid_cap_message
        self._cap_db: float = LevelStageConstants.DEFAULT_CAP_DB
        self._has_processed: bool = False
        self._clipped_total: int = 0
        self._last_clip_hits: int = 0
        self._last_cap_hits: int = 0
        self._smoother: ParameterSmoother = ParameterSmoother(
            initial_value=LevelStageConstants.SAFETY_LIMIT,
            sample_rate=sample_rate,
            smooth_ms=default_smooth_ms,
        )
        cap = LevelStageConstants.INITIAL_RAMP_CAPACITY
        self._cap_ramp: np.ndarray = np.ones(cap, dtype=np.float32)
        self._abs_scratch: np.ndarray = np.zeros(cap, dtype=np.float32)

    def _target(self) -> float:
        return min(LevelStageConstants.SAFETY_LIMIT, DspUnitConverter.db_to_linear(self._cap_db))

    def configure(self, sample_rate: int) -> bool:
        """Reconfigure smoother coefficients and snap to the current ceiling."""
        self._sample_rate = sample_rate
        self._smoother.configure(sample_rate=sample_rate, smooth_ms=self._smooth_ms)
        self._smoother.reset(self._target())
        return True

    def restore_defaults(self) -> bool:
        """Return to the default ceiling and smoothing, clear counters, snap to the safety limit."""
        self._cap_db = LevelStageConstants.DEFAULT_CAP_DB
        self._smooth_ms = self._default_smooth_ms
        self._clipped_total = 0
        self._last_clip_hits = 0
        self._last_cap_hits = 0
        self._has_processed = False
        self._smoother.configure(sample_rate=self._sample_rate, smooth_ms=self._smooth_ms)
        self._smoother.reset(LevelStageConstants.SAFETY_LIMIT)
        return True

    def set_cap_db(self, value: object) -> ServiceResult[float]:
        """Validate and apply the ceiling in dBFS; returns the parsed value."""
        parsed = DspValueValidator.parse_finite_float(
            value,
            LevelStageConstants.MIN_CAP_DB,
            LevelStageConstants.MAX_CAP_DB,
            self._invalid_cap_message,
        )
        cap_db = parsed.get_data()
        if parsed.is_err() or cap_db is None:
            return ServiceResult.err(parsed.get_message(), code=parsed.get_code())
        self._cap_db = cap_db
        self._smoother.set_target(self._target(), immediate=not self._has_processed)
        return ServiceResult.ok(cap_db)

    def set_smooth_ms(self, ms: float) -> bool:
        """Apply an already validated smoothing time constant."""
        self._smooth_ms = ms
        self._smoother.configure(sample_rate=self._sample_rate, smooth_ms=ms)
        return True

    def get_cap_db(self) -> float:
        """Return the configured ceiling in dBFS."""
        return self._cap_db

    def get_last_clip_hits(self) -> int:
        """Samples over the safety limit in the last block."""
        return self._last_clip_hits

    def get_last_cap_hits(self) -> int:
        """Samples over the smoothed cap in the last block."""
        return self._last_cap_hits

    def get_total_clipped(self) -> int:
        """Cumulative samples over the safety limit since the last reset."""
        return self._clipped_total

    def reset(self) -> bool:
        """Snap to the ceiling, clear counters and the first-block flag."""
        self._clipped_total = 0
        self._last_clip_hits = 0
        self._last_cap_hits = 0
        self._has_processed = False
        self._smoother.reset(self._target())
        return True

    def process_inplace(self, buf: np.ndarray, n: int) -> bool:
        """Count limit and cap hits, then clip buf[:n] to the smoothed ceiling."""
        self._cap_ramp = ScratchBuffer.ensure(self._cap_ramp, n, DspConstants.UNITY)
        self._abs_scratch = ScratchBuffer.ensure(self._abs_scratch, n)
        self._smoother.fill_ramp(self._cap_ramp, n)
        np.minimum(
            self._cap_ramp[:n],
            np.float32(LevelStageConstants.SAFETY_LIMIT),
            out=self._cap_ramp[:n],
        )
        np.abs(buf[:n], out=self._abs_scratch[:n])
        self._last_clip_hits = int(
            np.count_nonzero(self._abs_scratch[:n] > LevelStageConstants.SAFETY_LIMIT)
        )
        self._last_cap_hits = int(np.count_nonzero(self._abs_scratch[:n] > self._cap_ramp[:n]))
        self._clipped_total += self._last_clip_hits
        np.clip(buf[:n], -self._cap_ramp[:n], self._cap_ramp[:n], out=buf[:n])
        self._has_processed = True
        return True
