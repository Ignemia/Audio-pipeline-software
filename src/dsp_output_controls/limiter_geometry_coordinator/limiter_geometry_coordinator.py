"""Manages lookahead/hold/true-peak windows, delay line, and KD-005 fade transitions."""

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
    """Owns window sizing, delay alignment, and fade-out/refill/fade-in transitions."""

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
            self.m_fade: GeometryFadeSequencer = GeometryFadeSequencer(sample_rate)
        except Exception as exc:
            raise RuntimeError("Failed to initialize LimiterGeometryCoordinator") from exc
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

    def m_rebuild_now(self, in_tp: TruePeakOversampler, out_tp: TruePeakOversampler) -> bool:
        """Clear the detectors and rebuild the windows at once; only before sound has run."""
        try:
            in_tp.m_reset()
            out_tp.m_reset()
            return self.m_reconfigure_windows()
        except Exception:
            return False
        finally:
            pass

    def m_arm_change(self) -> bool:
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

    def m_advance_phase(
        self, in_tp: TruePeakOversampler, out_tp: TruePeakOversampler
    ) -> bool:
        """Advance fade-out -> refill -> fade-in -> idle; False when a part of it failed."""
        try:
            phase = self.m_fade.m_get_phase()
            if phase is GeometryFadePhase.FADE_OUT:
                self.m_geometry_pending = False
                results = (
                    self.m_reconfigure_windows(),
                    in_tp.m_reset(),
                    out_tp.m_reset(),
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
        """Reset fade, windows, and delay line."""
        try:
            self.m_geometry_pending = False
            results = (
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
