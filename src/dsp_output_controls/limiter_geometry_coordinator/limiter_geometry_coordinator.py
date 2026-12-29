"""Manages lookahead/hold/true-peak windows, delay line, and KD-005 fade transitions."""

import numpy as np

from src.dsp_math import (
    CascadedBoxSmoother,
    CircularDelayLine,
    DspConstants,
    DspUnitConverter,
    SlidingWindowMin,
    TruePeakOversampler,
)
from src.dsp_output_controls.enums import GeometryFadePhase
from src.dsp_output_controls.geometry_fade_sequencer import GeometryFadeSequencer
from src.dsp_output_controls.safety_limiter_constants import SafetyLimiterConstants


class LimiterGeometryCoordinator:
    """Owns windows, delay line, peak detectors, and the fade that hides a change of them.

    A staged value takes effect at once before the first block, and through the fade after it.
    """

    def __init__(
        self,
        sample_rate: int,
        lookahead_ms: float,
        hold_ms: float,
        true_peak: bool,
        capacity: int,
    ) -> None:
        """Initialize window, delay, and fade components."""
        try:
            self.m_sample_rate: int = sample_rate
            self.m_lookahead_ms: float = lookahead_ms
            self.m_hold_ms: float = hold_ms
            self.m_true_peak: bool = true_peak
            self.m_active_true_peak: bool = true_peak
            self.m_geometry_pending: bool = False
            self.m_span_samples: int = 0
            self.m_min_window_len: int = 1
            self.m_min_win: SlidingWindowMin = SlidingWindowMin(1, capacity)
            self.m_box_smooth: CascadedBoxSmoother = CascadedBoxSmoother(
                span_samples=0, initial_value=DspConstants.ZERO, capacity=capacity
            )
            self.m_delay: CircularDelayLine = CircularDelayLine(
                SafetyLimiterConstants.MAX_DELAY_SAMPLES
            )
            self.m_in_tp: TruePeakOversampler = TruePeakOversampler(capacity)
            self.m_out_tp: TruePeakOversampler = TruePeakOversampler(capacity)
            self.m_fade: GeometryFadeSequencer = GeometryFadeSequencer(sample_rate)
            self.__m_has_run: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize LimiterGeometryCoordinator") from exc
        finally:
            pass

    def m_stage_lookahead_ms(self, lookahead_ms: float) -> bool:
        """Change the look-ahead; False when the change could not be started."""
        try:
            self.m_lookahead_ms = lookahead_ms
            return self.__m_request_change()
        except Exception:
            return False
        finally:
            pass

    def m_stage_hold_ms(self, hold_ms: float) -> bool:
        """Change the hold time; False when the change could not be started."""
        try:
            self.m_hold_ms = hold_ms
            return self.__m_request_change()
        except Exception:
            return False
        finally:
            pass

    def m_stage_true_peak(self, is_true_peak: bool) -> bool:
        """Switch true-peak detection; False when the change could not be started."""
        try:
            if is_true_peak == self.m_true_peak:
                return True
            self.m_true_peak = is_true_peak
            return self.__m_request_change()
        except Exception:
            return False
        finally:
            pass

    def __m_request_change(self) -> bool:
        """Take over the staged values: at once while silent, else through the fade."""
        try:
            return self.__m_arm_change() if self.__m_has_run else self.__m_rebuild_now()
        except Exception:
            return False
        finally:
            pass

    def m_compute_span(self) -> int:
        """Return box-smoother span for staged lookahead."""
        try:
            return DspUnitConverter.s_MsToSamples(self.m_lookahead_ms, self.m_sample_rate)
        except Exception:
            return 0
        finally:
            pass

    def m_compute_min_len(self) -> int:
        """Return sliding-minimum length for staged lookahead, hold, and truePeak."""
        try:
            hold_raw = DspUnitConverter.s_MsToSamples(self.m_hold_ms, self.m_sample_rate)
            floor = (
                SafetyLimiterConstants.MIN_TP_HOLD_SAMPLES
                if self.m_true_peak
                else SafetyLimiterConstants.MIN_HOLD_SAMPLES
            )
            return self.m_compute_span() + 1 + max(floor, hold_raw)
        except Exception:
            return 1
        finally:
            pass

    def m_reconfigure_windows(self) -> bool:
        """Rebuild sliding-minimum and box-smoother windows for staged geometry."""
        try:
            min_len = self.m_compute_min_len()
            span = self.m_compute_span()
            rebuilt = True
            if min_len != self.m_min_window_len:
                self.m_min_window_len = min_len
                rebuilt = self.m_min_win.m_configure(min_len)
            if span != self.m_span_samples:
                self.m_span_samples = span
                if not self.m_box_smooth.m_configure(
                    span_samples=span, initial_value=DspConstants.ZERO
                ):
                    rebuilt = False
            self.m_active_true_peak = self.m_true_peak
            return rebuilt
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Reconfigure rate-dependent fade, windows, and delay line."""
        try:
            self.m_sample_rate = sample_rate
            faded = self.m_fade.m_configure(sample_rate)
            self.m_geometry_pending = False
            results = (
                faded,
                self.m_reconfigure_windows(),
                self.m_min_win.m_configure(self.m_min_window_len),
                self.m_box_smooth.m_configure(
                    self.m_span_samples, initial_value=DspConstants.ZERO
                ),
                self.m_delay.m_configure(
                    max(
                        SafetyLimiterConstants.MAX_DELAY_SAMPLES,
                        self.m_span_samples + TruePeakOversampler.GROUP_DELAY_SAMPLES + 1,
                    )
                ),
            )
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def __m_rebuild_now(self) -> bool:
        """Clear the detectors and rebuild the windows at once; only before sound has run."""
        try:
            cleared = self.m_in_tp.m_reset() and self.m_out_tp.m_reset()
            return self.m_reconfigure_windows() and cleared
        except Exception:
            return False
        finally:
            pass

    def __m_arm_change(self) -> bool:
        """Start the fade-out for a staged change; the audio thread rebuilds at the null."""
        try:
            staged = (
                self.m_compute_span() != self.m_span_samples
                or self.m_compute_min_len() != self.m_min_window_len
                or self.m_active_true_peak != self.m_true_peak
            )
            if self.m_geometry_pending or staged:
                self.m_geometry_pending = True
                return self.m_fade.m_request_transition() is GeometryFadePhase.FADE_OUT
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_block_length(self, wanted: int) -> int:
        """Return how many of wanted samples one block may have: a fade phase must end it."""
        try:
            if self.m_fade.m_is_idle():
                return wanted
            return min(wanted, self.m_fade.m_get_samples_remaining())
        except Exception as exc:
            raise RuntimeError("The length of the block is unknown") from exc
        finally:
            pass

    def m_apply_fade_into(self, audio_buffer: np.ndarray, sample_count: int) -> bool:
        """Fade a limited block while a change is under way; from now on changes need a fade."""
        try:
            self.__m_has_run = True
            if self.m_fade.m_is_idle():
                return True
            return self.m_fade.m_apply_ramp_into(audio_buffer, sample_count)
        except Exception:
            return False
        finally:
            pass

    def m_is_phase_complete(self) -> bool:
        """Return True when m_advance_phase must be called before the next block."""
        try:
            return self.m_fade.m_is_phase_complete()
        except Exception:
            return False
        finally:
            pass

    def m_is_faded_out(self) -> bool:
        """Return True at the silent point of a change, where all history may be dropped."""
        try:
            return (
                self.m_fade.m_get_phase() is GeometryFadePhase.FADE_OUT
                and self.m_fade.m_is_phase_complete()
            )
        except Exception:
            return False
        finally:
            pass

    def m_advance_phase(self) -> bool:
        """Advance fade-out -> refill -> fade-in -> idle; False when a part of it failed."""
        try:
            phase = self.m_fade.m_get_phase()
            if phase is GeometryFadePhase.FADE_OUT:
                self.m_geometry_pending = False
                results = (
                    self.m_reconfigure_windows(),
                    self.m_in_tp.m_reset(),
                    self.m_out_tp.m_reset(),
                    self.m_min_win.m_reset(),
                    self.m_box_smooth.m_reset(initial_value=DspConstants.ZERO),
                    self.m_delay.m_reset(),
                )
                refill = self.m_fade.m_begin_refill(self.m_get_latency_samples())
                return all(results) and refill is GeometryFadePhase.REFILL
            if phase is GeometryFadePhase.REFILL:
                return self.m_fade.m_begin_restore() is GeometryFadePhase.FADE_IN
            return self.m_fade.m_finish() is GeometryFadePhase.IDLE
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return exact integer audio delay alignment in samples."""
        try:
            if self.m_active_true_peak:
                return self.m_span_samples + TruePeakOversampler.GROUP_DELAY_SAMPLES
            return self.m_span_samples
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset fade, windows, detectors, and delay line."""
        try:
            self.__m_has_run = False
            self.m_geometry_pending = False
            results = (
                self.m_in_tp.m_reset(),
                self.m_out_tp.m_reset(),
                self.m_fade.m_reset(),
                self.m_reconfigure_windows(),
                self.m_min_win.m_reset(),
                self.m_box_smooth.m_reset(initial_value=DspConstants.ZERO),
                self.m_delay.m_reset(),
            )
            return all(results)
        except Exception:
            return False
        finally:
            pass
