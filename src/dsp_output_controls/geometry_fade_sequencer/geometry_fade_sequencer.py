"""Zero-allocation fade-out / fade-in sequencer for live geometry changes."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants, DspUnitConverter, ScratchBuffer
from src.dsp_output_controls.enums import GeometryFadePhase
from src.dsp_output_controls.level_stage_constants import LevelStageConstants


class GeometryFadeSequencer:
    """Pre-allocated linear ramp state machine for live geometry transitions."""

    MIN_FADE_SAMPLES: int = 2

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        fade_ms: float = LevelStageConstants.LIMITER_GEOMETRY_FADE_MS,
    ) -> None:
        """Initialize ramp buffers and configure initial fade duration."""
        try:
            self.__m_sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
            self.__m_fade_ms: float = LevelStageConstants.LIMITER_GEOMETRY_FADE_MS
            self.__m_fade_samples: int = self.MIN_FADE_SAMPLES
            self.__m_phase: GeometryFadePhase = GeometryFadePhase.IDLE
            self.__m_remaining: int = 0
            self.__m_ramp_pos: int = 0
            self.__m_gain: float = DspConstants.UNITY
            self.__m_desc_unit: np.ndarray = np.zeros(
                self.MIN_FADE_SAMPLES, dtype=np.float32
            )
            self.__m_asc_unit: np.ndarray = np.zeros(self.MIN_FADE_SAMPLES, dtype=np.float32)
            self.__m_ramp_buf: np.ndarray = np.zeros(self.MIN_FADE_SAMPLES, dtype=np.float32)
            self.m_configure(sample_rate=sample_rate, fade_ms=fade_ms)
        except Exception as exc:
            raise RuntimeError("Failed to initialize GeometryFadeSequencer") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, fade_ms: float) -> bool:
        """Rebuild ramp tables for rate or duration and cancel running transition."""
        try:
            if (
                isinstance(sample_rate, bool)
                or not isinstance(sample_rate, int)
                or sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
            ):
                return False
            self.__m_sample_rate = sample_rate
            self.__m_fade_ms = max(
                LevelStageConstants.LIMITER_MIN_GEOMETRY_FADE_MS, float(fade_ms)
            )
            self.__m_fade_samples = max(
                self.MIN_FADE_SAMPLES,
                DspUnitConverter.s_MsToSamples(self.__m_fade_ms, sample_rate),
            )
            steps = np.arange(self.__m_fade_samples, dtype=np.float64)
            span = float(self.__m_fade_samples - 1)
            self.__m_desc_unit = ((span - steps) / span).astype(np.float32)
            ascending = (steps + DspConstants.UNITY) / float(self.__m_fade_samples)
            self.__m_asc_unit = ascending.astype(np.float32)
            self.__m_ramp_buf = ScratchBuffer.s_Ensure(
                self.__m_ramp_buf, self.__m_fade_samples, fill=0.0
            )
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_request_transition(self) -> GeometryFadePhase:
        """Arm a descending ramp from current gain."""
        try:
            self.__m_load_ramp(self.__m_desc_unit, self.__m_gain)
            self.__m_phase = GeometryFadePhase.FADE_OUT
            self.__m_remaining = self.__m_fade_samples
            self.__m_ramp_pos = 0
            return self.__m_phase
        except Exception:
            return GeometryFadePhase.IDLE
        finally:
            pass

    def m_begin_refill(self, samples: int) -> GeometryFadePhase:
        """Hold restore ramp while emptied delay line refills with silence."""
        try:
            self.__m_phase = GeometryFadePhase.REFILL
            self.__m_remaining = max(0, samples)
            self.__m_ramp_pos = 0
            self.__m_gain = DspConstants.ZERO
            return self.__m_phase
        except Exception:
            return GeometryFadePhase.IDLE
        finally:
            pass

    def m_begin_restore(self) -> GeometryFadePhase:
        """Arm the ascending ramp once owner rebuilt state at the null."""
        try:
            self.__m_load_ramp(self.__m_asc_unit, DspConstants.UNITY)
            self.__m_phase = GeometryFadePhase.FADE_IN
            self.__m_remaining = self.__m_fade_samples
            self.__m_ramp_pos = 0
            return self.__m_phase
        except Exception:
            return GeometryFadePhase.IDLE
        finally:
            pass

    def m_finish(self) -> GeometryFadePhase:
        """Return to idle unity gain once ascending ramp is consumed."""
        try:
            self.m_reset()
            return self.__m_phase
        except Exception:
            return GeometryFadePhase.IDLE
        finally:
            pass

    def m_apply_ramp_into(self, buf: np.ndarray, count: int) -> bool:
        """Scale buf[:count] by next ramp segment and advance cursor."""
        try:
            if buf is None or count <= 0:
                return count <= 0
            if self.__m_phase is GeometryFadePhase.IDLE:
                return True
            if self.__m_phase is GeometryFadePhase.REFILL:
                self.__m_remaining -= count
                return True
            end = self.__m_ramp_pos + count
            if end > self.__m_fade_samples or buf.shape[0] < count:
                return False
            segment = self.__m_ramp_buf[self.__m_ramp_pos : end]
            np.multiply(buf[:count], segment, out=buf[:count], casting="unsafe")
            self.__m_ramp_pos = end
            self.__m_remaining -= count
            self.__m_gain = float(segment[count - 1])
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_load_ramp(self, unit: np.ndarray, scale: float) -> bool:
        """Copy unit ramp scaled by scale into pre-allocated ramp buffer."""
        try:
            count = self.__m_fade_samples
            np.multiply(unit[:count], np.float32(scale), out=self.__m_ramp_buf[:count])
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_phase(self) -> GeometryFadePhase:
        """Return the current transition phase."""
        try:
            return self.__m_phase
        except Exception:
            return GeometryFadePhase.IDLE
        finally:
            pass

    def m_get_samples_remaining(self) -> int:
        """Return how many samples of current phase remain."""
        try:
            return self.__m_remaining
        except Exception:
            return 0
        finally:
            pass

    def m_get_fade_samples(self) -> int:
        """Return ramp length per phase in samples."""
        try:
            return self.__m_fade_samples
        except Exception:
            return self.MIN_FADE_SAMPLES
        finally:
            pass

    def m_get_fade_ms(self) -> float:
        """Return configured ramp length per phase in milliseconds."""
        try:
            return self.__m_fade_ms
        except Exception:
            return LevelStageConstants.LIMITER_GEOMETRY_FADE_MS
        finally:
            pass

    def m_get_gain(self) -> float:
        """Return ramp gain last applied to an output block."""
        try:
            return self.__m_gain
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    def m_is_idle(self) -> bool:
        """Return True while no transition ramp is running."""
        try:
            return self.__m_phase is GeometryFadePhase.IDLE
        except Exception:
            return True
        finally:
            pass

    def m_is_phase_complete(self) -> bool:
        """Return True when current phase consumed every ramp sample."""
        try:
            return self.__m_phase.m_is_active() and self.__m_remaining <= 0
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Cancel any transition and restore unity gain."""
        try:
            self.__m_phase = GeometryFadePhase.IDLE
            self.__m_remaining = 0
            self.__m_ramp_pos = 0
            self.__m_gain = DspConstants.UNITY
            return True
        except Exception:
            return False
        finally:
            pass
