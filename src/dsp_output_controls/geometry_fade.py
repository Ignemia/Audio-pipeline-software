"""Zero-allocation fade-out / fade-in sequencer for live level-stage geometry changes.

Rebuilding the sliding-minimum and box-smoother windows while the delay line still holds loud
audio lets un-analyzed samples through the ceiling, and cutting straight to silence rings in the
4x BS.1770 True-Peak filter. Ducking the output to zero first, rebuilding at the null, and
restoring afterwards holds the ceiling across every swept geometry change
(``docs/dsp_research/limiter_node_validation.md`` section 4.3, ``KD-005``).

The rebuild empties the delay line, so the restored ramp is held off for exactly the stage latency:
a restore ramp spent on the silent refill would leave the first re-emerging sample at full gain,
which measured as a ``27x`` sample-to-sample discontinuity on a ``180 Hz`` tone.
"""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants, ScratchBuffer
from src.dsp_output_controls.constants import LevelStageConstants
from src.dsp_output_controls.geometry_fade_phase import GeometryFadePhase


class GeometryFadeSequencer:
    """Pre-allocated linear ramp state machine; the owner rebuilds its state at the ramp null."""

    MIN_FADE_SAMPLES: int = 2

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        fade_ms: float = LevelStageConstants.LIMITER_GEOMETRY_FADE_MS,
    ) -> None:
        self._sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
        self._fade_ms: float = LevelStageConstants.LIMITER_GEOMETRY_FADE_MS
        self._fade_samples: int = self.MIN_FADE_SAMPLES
        self._phase: GeometryFadePhase = GeometryFadePhase.IDLE
        self._remaining: int = 0
        self._ramp_pos: int = 0
        self._gain: float = DspConstants.UNITY
        self._desc_unit: np.ndarray = np.zeros(self.MIN_FADE_SAMPLES, dtype=np.float32)
        self._asc_unit: np.ndarray = np.zeros(self.MIN_FADE_SAMPLES, dtype=np.float32)
        self._ramp_buf: np.ndarray = np.zeros(self.MIN_FADE_SAMPLES, dtype=np.float32)
        self.configure(sample_rate=sample_rate, fade_ms=fade_ms)

    def configure(self, sample_rate: int, fade_ms: float) -> bool:
        """Rebuild the ramp tables for a new rate or duration and cancel a running transition."""
        if (
            isinstance(sample_rate, bool)
            or not isinstance(sample_rate, int)
            or sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
        ):
            return False
        self._sample_rate = sample_rate
        self._fade_ms = max(LevelStageConstants.LIMITER_MIN_GEOMETRY_FADE_MS, float(fade_ms))
        self._fade_samples = max(
            self.MIN_FADE_SAMPLES,
            round(self._fade_ms * float(sample_rate) / DspConstants.MS_PER_SEC),
        )
        steps = np.arange(self._fade_samples, dtype=np.float64)
        span = float(self._fade_samples - 1)
        self._desc_unit = ((span - steps) / span).astype(np.float32)
        ascending = (steps + DspConstants.UNITY) / float(self._fade_samples)
        self._asc_unit = ascending.astype(np.float32)
        self._ramp_buf = ScratchBuffer.ensure(self._ramp_buf, self._fade_samples, fill=0.0)
        return self.reset()

    def request_transition(self) -> GeometryFadePhase:
        """Arm a descending ramp from the current gain; re-arming mid-ramp stays continuous."""
        self._load_ramp(self._desc_unit, self._gain)
        self._phase = GeometryFadePhase.FADE_OUT
        self._remaining = self._fade_samples
        self._ramp_pos = 0
        return self._phase

    def begin_refill(self, samples: int) -> GeometryFadePhase:
        """Hold the restore ramp while the owner's emptied delay line refills with silence."""
        self._phase = GeometryFadePhase.REFILL
        self._remaining = max(0, samples)
        self._ramp_pos = 0
        self._gain = DspConstants.ZERO
        return self._phase

    def begin_restore(self) -> GeometryFadePhase:
        """Arm the ascending ramp; called by the owner once it rebuilt its state at the null."""
        self._load_ramp(self._asc_unit, DspConstants.UNITY)
        self._phase = GeometryFadePhase.FADE_IN
        self._remaining = self._fade_samples
        self._ramp_pos = 0
        return self._phase

    def finish(self) -> GeometryFadePhase:
        """Return to idle unity gain once the ascending ramp has been consumed."""
        self.reset()
        return self._phase

    def apply_ramp_into(self, buf: np.ndarray, count: int) -> bool:
        """Scale buf[:count] by the next ramp segment and advance the transition cursor."""
        if count <= 0:
            return True
        if self._phase is GeometryFadePhase.IDLE:
            return True
        if self._phase is GeometryFadePhase.REFILL:
            self._remaining -= count
            return True
        end = self._ramp_pos + count
        if end > self._fade_samples or buf.shape[0] < count:
            return False
        segment = self._ramp_buf[self._ramp_pos : end]
        np.multiply(buf[:count], segment, out=buf[:count], casting="unsafe")
        self._ramp_pos = end
        self._remaining -= count
        self._gain = float(segment[count - 1])
        return True

    def _load_ramp(self, unit: np.ndarray, scale: float) -> bool:
        """Copy a unit ramp scaled by the current gain into the pre-allocated ramp buffer."""
        count = self._fade_samples
        np.multiply(unit[:count], np.float32(scale), out=self._ramp_buf[:count])
        return True

    def get_phase(self) -> GeometryFadePhase:
        """Return the current transition phase."""
        return self._phase

    def get_samples_remaining(self) -> int:
        """Return how many samples of the current phase still have to be ramped."""
        return self._remaining

    def get_fade_samples(self) -> int:
        """Return the ramp length per phase in samples at the configured sample rate."""
        return self._fade_samples

    def get_fade_ms(self) -> float:
        """Return the configured ramp length per phase in milliseconds."""
        return self._fade_ms

    def get_gain(self) -> float:
        """Return the ramp gain last applied to an output block."""
        return self._gain

    def is_idle(self) -> bool:
        """Return True while no transition ramp is running."""
        return self._phase is GeometryFadePhase.IDLE

    def is_phase_complete(self) -> bool:
        """Return True when the current phase consumed every one of its ramp samples."""
        return self._phase.is_active() and self._remaining <= 0

    def reset(self) -> bool:
        """Cancel any transition and restore unity gain."""
        self._phase = GeometryFadePhase.IDLE
        self._remaining = 0
        self._ramp_pos = 0
        self._gain = DspConstants.UNITY
        return True
