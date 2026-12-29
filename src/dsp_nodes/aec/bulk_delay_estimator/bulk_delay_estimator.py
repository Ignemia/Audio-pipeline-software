"""GCC-PHAT cross-correlator estimating speaker-to-mic delay (0-250 ms) with lock hysteresis."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import CircularDelayLine, DspConstants, DspUnitConverter, LevelMeter
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.delay_lock_supervisor import DelayLockSupervisor
from src.dsp_nodes.aec.gcc_phat_search import GccPhatSearch


class BulkDelayEstimator:
    """GCC-PHAT cross-correlator estimating speaker-to-mic delay with lock hysteresis."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Initialize circular reference delay line, history windows, and lock supervisor."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_max_delay_samples: int = AecConstants.DEFAULT_MAX_DELAY_SAMPLES
            self.__m_delay_line: CircularDelayLine = CircularDelayLine(
                max_delay_samples=AecConstants.DEFAULT_MAX_DELAY_SAMPLES
            )
            self.__m_lock_supervisor: DelayLockSupervisor = DelayLockSupervisor(
                sample_rate=sample_rate
            )
            self.__m_ref_hist: np.ndarray = np.zeros(
                AecConstants.CORR_WINDOW_SAMPLES, dtype=np.float32
            )
            self.__m_mic_hist: np.ndarray = np.zeros(
                AecConstants.CORR_WINDOW_SAMPLES, dtype=np.float32
            )
            self.__m_squares: np.ndarray = np.zeros(
                AecConstants.CORR_WINDOW_SAMPLES, dtype=np.float32
            )
            self.__m_search: GccPhatSearch = GccPhatSearch()
            self.__m_block_counter: int = 0
            self.__m_estimated_lag: int = 0
            self.__m_applied_delay: int = 0
            self.__m_prev_candidate_lag: int = -1
            self.__m_missed_peaks: int = 0
            self.__m_cand_streak: int = 0
            self.__m_is_locked: bool = False
            self.__m_delay_jumped: bool = False
            self.__m_has_aligned: bool = False  # nothing learned at any delay before
            self.__m_psr_score: float = DspConstants.ZERO
            if not self.m_configure(sample_rate):
                raise RuntimeError("Failed configuring BulkDelayEstimator")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing BulkDelayEstimator: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Resize circular delay bounds for sample_rate."""
        try:
            rate_hz = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.m_sample_rate = rate_hz
            self.__m_max_delay_samples = max(
                AecConstants.PBFDAF_BLOCK_SIZE,
                DspUnitConverter.s_MsToSamples(AecConstants.MAX_DELAY_MS, rate_hz),
            )
            self.__m_delay_line.m_configure(max_delay_samples=self.__m_max_delay_samples)
            self.__m_lock_supervisor.m_configure(sample_rate=rate_hz)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear correlation history, lock supervisor, and delay estimate."""
        try:
            self.__m_lock_supervisor.m_reset()
            self.__m_estimated_lag = 0
            self.__m_applied_delay = 0
            self.__m_is_locked = False
            self.__m_delay_jumped = False
            self.__m_has_aligned = False
            self.__m_psr_score = DspConstants.ZERO
            return self.m_clear_history()
        except Exception:
            return False
        finally:
            pass

    def m_clear_history(self) -> bool:
        """Forget stored sound and delay candidates; keep the applied delay and its lock."""
        try:
            self.__m_search.m_cancel()
            self.__m_delay_line.m_reset()
            self.__m_ref_hist.fill(DspConstants.ZERO)
            self.__m_mic_hist.fill(DspConstants.ZERO)
            self.__m_block_counter = 0
            self.__m_prev_candidate_lag = -1
            self.__m_cand_streak = 0
            self.__m_missed_peaks = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_consume_delay_jump(self) -> bool:
        """Return True once after the applied delay moved by more than one hop."""
        try:
            if self.__m_delay_jumped:
                self.__m_delay_jumped = False
                return True
            return False
        except Exception:
            return False
        finally:
            pass

    def m_get_estimated_delay_ms(self) -> float:
        """Return the bulk delay in ms: the GCC-PHAT estimate, or the set value in manual mode."""
        try:
            return DspUnitConverter.s_SamplesToMs(self.__m_estimated_lag, self.m_sample_rate)
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_applied_delay_samples(self) -> int:
        """Return delay currently applied to reference before PBFDAF."""
        try:
            return self.__m_applied_delay
        except Exception:
            return 0
        finally:
            pass

    def m_is_locked(self) -> bool:
        """Return True once consecutive GCC-PHAT peaks agree."""
        try:
            return self.__m_is_locked
        except Exception:
            return False
        finally:
            pass

    def m_get_unlock_count(self) -> int:
        """Return cumulative adaptive Tier-2 delay unlock transitions."""
        try:
            return self.__m_lock_supervisor.m_get_unlock_count()
        except Exception:
            return 0
        finally:
            pass

    def __m_count_missed_peak(self) -> bool:
        """Forget the candidate delay after too many evaluations without a usable peak.

        A weak real echo misses some evaluations and still has to lock, but two chance hits
        far apart must not count as agreeing peaks.
        """
        try:
            self.__m_missed_peaks += 1
            if self.__m_missed_peaks <= AecConstants.CORR_STREAK_MAX_MISSED:
                return False
            self.__m_prev_candidate_lag = -1
            self.__m_cand_streak = 0
            return True
        except Exception as exc:
            raise RuntimeError(f"Missed-peak count failed: {exc}") from exc
        finally:
            pass

    def __m_judge_search(
        self,
        current_erle_db: float,
        tail_samples: int,
        divergence_resets: int,
    ) -> bool:
        """Evaluate the peak of an ended search and apply non-destructive re-lock hysteresis."""
        try:
            res = self.__m_search.m_get_peak()
            if res is None:
                self.__m_count_missed_peak()
                return False
            peak_idx, psr = res
            self.__m_psr_score = psr
            min_psr = (
                AecConstants.CORR_RELOCK_MIN_PSR
                if self.__m_is_locked
                else AecConstants.CORR_MIN_PSR
            )
            if psr < min_psr:
                self.__m_count_missed_peak()
                return False
            self.__m_missed_peaks = 0

            if (
                self.__m_prev_candidate_lag >= 0
                and abs(peak_idx - self.__m_prev_candidate_lag)
                <= AecConstants.CORR_LOCK_TOLERANCE_SAMPLES
            ):
                self.__m_cand_streak += 1
            else:
                self.__m_cand_streak = 1
            self.__m_prev_candidate_lag = peak_idx

            req_streak = (
                AecConstants.CORR_RELOCK_STREAK
                if self.__m_is_locked
                else AecConstants.CORR_INIT_STREAK
            )
            if self.__m_cand_streak < req_streak:
                return True

            new_applied = (
                0
                if peak_idx < AecConstants.ZERO_DELAY_FAST_ZONE_SAMPLES
                else max(0, peak_idx - AecConstants.CORR_PRE_MARGIN_SAMPLES)
            )
            healthy_tail = (
                tail_samples > AecConstants.DELAY_TAIL_GUARD_MARGIN
                and self.__m_applied_delay
                <= peak_idx
                < (self.__m_applied_delay + tail_samples - AecConstants.DELAY_TAIL_GUARD_MARGIN)
            )
            front_half_limit = self.__m_applied_delay + round(
                float(tail_samples) * AecConstants.DELAY_DEGRADED_HEADROOM_FRAC
            )
            degraded_tail_ok = (
                tail_samples > AecConstants.DELAY_TAIL_GUARD_MARGIN
                and self.__m_applied_delay <= peak_idx < front_half_limit
            )
            use_healthy = current_erle_db >= AecConstants.DELAY_RESET_BYPASS_ERLE_DB or (
                self.__m_is_locked and not self.__m_lock_supervisor.m_is_degraded()
            )
            in_tail = healthy_tail if use_healthy else degraded_tail_ok
            if not in_tail:
                self.__m_apply_delay(new_applied)
                self.__m_estimated_lag = peak_idx
                self.__m_lock_supervisor.m_on_lock_acquired(divergence_resets)
            else:
                if not self.__m_is_locked or self.__m_lock_supervisor.m_is_degraded():
                    self.__m_estimated_lag = peak_idx
                if not self.__m_is_locked:
                    self.__m_lock_supervisor.m_on_lock_acquired(divergence_resets)
                elif degraded_tail_ok:
                    self.__m_lock_supervisor.m_on_in_tail_confirmed(divergence_resets)
            self.__m_is_locked = True
            return True
        except Exception as exc:
            raise RuntimeError(f"GCC-PHAT delay search failed: {exc}") from exc
        finally:
            pass

    def __m_apply_delay(self, delay_samples: int) -> bool:
        """Delay the reference by delay_samples; True for a jump that the filter cannot follow.

        What the adaptive filter learned belongs to the old delay.
        """
        try:
            distance = abs(delay_samples - self.__m_applied_delay)
            self.__m_applied_delay = delay_samples
            if not self.__m_has_aligned or distance <= AecConstants.PBFDAF_BLOCK_SIZE:
                return False
            self.__m_delay_jumped = True
            return True
        except Exception as exc:
            raise RuntimeError(f"Reference delay was not applied: {exc}") from exc
        finally:
            pass

    def m_push_history(self, ref_in: np.ndarray, mic_in: np.ndarray) -> bool:
        """Store one hop for the delay search; also in manual mode, for a later search."""
        try:
            block_length = int(ref_in.shape[0])
            hist_len = self.__m_ref_hist.shape[0]
            if block_length >= hist_len:
                newest = slice(block_length - hist_len, block_length)
                np.copyto(self.__m_ref_hist, ref_in[newest], casting="unsafe")
                np.copyto(self.__m_mic_hist, mic_in[newest], casting="unsafe")
            else:
                keep = hist_len - block_length
                self.__m_ref_hist[:keep] = self.__m_ref_hist[block_length:]
                self.__m_ref_hist[keep:] = ref_in[:block_length]
                self.__m_mic_hist[:keep] = self.__m_mic_hist[block_length:]
                self.__m_mic_hist[keep:] = mic_in[:block_length]

            return True
        except Exception as exc:
            raise RuntimeError(f"Delay search history failed: {exc}") from exc
        finally:
            pass

    def m_track_delay(
        self,
        ref_in: np.ndarray,
        current_erle_db: float,
        tail_samples: int,
        dtd_active: bool,
        has_ref: bool,
        divergence_resets: int,
    ) -> bool:
        """Automatic mode: search the delay in the history; True on the hop that ends a search.

        A search starts every few hops and does one part per hop, so it ends some hops later.
        """
        try:
            allow_dtd_probe, trigger_unlock = self.__m_lock_supervisor.m_observe(
                is_locked=self.__m_is_locked,
                has_ref=has_ref,
                ref_energy=LevelMeter.s_Power(ref_in, scratch=self.__m_squares),
                erle_db=current_erle_db,
                divergence_resets=divergence_resets,
            )
            if trigger_unlock:
                self.__m_is_locked = False
                self.__m_prev_candidate_lag = -1
                self.__m_cand_streak = 0
                self.__m_search.m_cancel()  # it belongs to the streak that ends here
            has_ended = self.__m_search.m_advance()
            if has_ended:
                self.__m_judge_search(
                    current_erle_db=current_erle_db,
                    tail_samples=tail_samples,
                    divergence_resets=divergence_resets,
                )
            if not has_ref:
                return has_ended
            self.__m_block_counter += 1
            is_due = self.__m_block_counter % AecConstants.CORR_UPDATE_INTERVAL_BLOCKS == 0
            is_masked = self.__m_is_locked and dtd_active and not allow_dtd_probe
            if is_due and not is_masked:
                self.__m_search.m_start(
                    self.__m_ref_hist, self.__m_mic_hist, self.__m_max_delay_samples
                )
            return has_ended
        except Exception as exc:
            raise RuntimeError(f"Delay tracking failed: {exc}") from exc
        finally:
            pass

    def m_set_manual_delay(self, delay_ms: float, divergence_resets: int) -> bool:
        """Manual mode: apply the delay the user has set; True when that was a jump."""
        try:
            samples = DspUnitConverter.s_Clamp(
                DspUnitConverter.s_MsToSamples(delay_ms, self.m_sample_rate),
                0,
                self.__m_max_delay_samples,
            )
            self.__m_search.m_cancel()
            self.__m_estimated_lag = samples
            self.__m_is_locked = True
            self.__m_lock_supervisor.m_on_lock_acquired(divergence_resets)
            return self.__m_apply_delay(samples)
        except Exception as exc:
            raise RuntimeError(f"Manual delay was not applied: {exc}") from exc
        finally:
            pass

    def m_align(self, ref_in: np.ndarray, aligned_out: np.ndarray) -> int:
        """Write the reference hop, delayed as last applied, into aligned_out."""
        try:
            self.__m_has_aligned = True
            return self.__m_delay_line.m_write_and_read(
                ref_in, aligned_out, delay_samples=self.__m_applied_delay
            )
        except Exception as exc:
            raise RuntimeError(f"BulkDelayEstimator align failed: {exc}") from exc
        finally:
            pass
