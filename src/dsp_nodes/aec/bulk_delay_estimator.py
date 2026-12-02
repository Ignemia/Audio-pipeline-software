"""AEC bulk delay estimator."""

import math
import numpy as np

from src.dsp_math import DspConstants, FftEngine
from src.dsp_core import (
    DspBaseConstants,
)
from src.dsp_math import (
    CircularDelayLine,
    DspPrimitiveConstants,
)
from src.dsp_nodes.aec.constants import AecConstants


class BulkDelayEstimator:
    """GCC-PHAT cross-correlator estimating speaker-to-mic delay (0-250 ms) with lock hysteresis."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        self._sample_rate: int = sample_rate
        self._max_delay_samples: int = AecConstants.DEFAULT_MAX_DELAY_SAMPLES
        self._delay_line: CircularDelayLine = CircularDelayLine(
            max_delay_samples=AecConstants.DEFAULT_MAX_DELAY_SAMPLES
        )
        self._ref_hist: np.ndarray = np.zeros(AecConstants.CORR_WINDOW_SAMPLES, dtype=np.float32)
        self._mic_hist: np.ndarray = np.zeros(AecConstants.CORR_WINDOW_SAMPLES, dtype=np.float32)
        self._block_counter: int = 0
        self._estimated_lag: int = 0
        self._applied_delay: int = 0
        self._prev_candidate_lag: int = -1
        self._cand_streak: int = 0
        self._is_locked: bool = False
        self._delay_jumped: bool = False
        self._psr_score: float = DspConstants.ZERO
        self.configure(sample_rate)

    def configure(self, sample_rate: int) -> bool:
        """Resize circular delay bounds cleanly for sample_rate."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        self._sample_rate = sr
        self._max_delay_samples = max(
            AecConstants.PBFDAF_BLOCK_SIZE,
            int(round((AecConstants.MAX_DELAY_MS / DspConstants.MS_PER_SEC) * float(sr))),
        )
        self._delay_line.configure(max_delay_samples=self._max_delay_samples)
        self.reset()
        return True

    def reset(self) -> bool:
        """Clear correlation history and unlock delay estimate."""
        self._delay_line.reset()
        self._ref_hist.fill(DspConstants.ZERO)
        self._mic_hist.fill(DspConstants.ZERO)
        self._block_counter = 0
        self._estimated_lag = 0
        self._applied_delay = 0
        self._prev_candidate_lag = -1
        self._cand_streak = 0
        self._is_locked = False
        self._delay_jumped = False
        self._psr_score = DspConstants.ZERO
        return True

    def consume_delay_jump(self) -> bool:
        """Return True once if auto delay jumped > 1 block on lock acquisition."""
        if self._delay_jumped:
            self._delay_jumped = False
            return True
        return False

    def get_estimated_delay_ms(self) -> float:
        """Return raw GCC-PHAT estimated bulk delay in milliseconds."""
        return (float(self._estimated_lag) * DspConstants.MS_PER_SEC) / float(self._sample_rate)

    def get_applied_delay_samples(self) -> int:
        """Return delay currently applied to reference before PBFDAF."""
        return self._applied_delay

    def is_locked(self) -> bool:
        """Return True once consecutive GCC-PHAT peaks agree cleanly."""
        return self._is_locked

    def _run_gcc_phat(
        self,
        current_erle_db: float = DspConstants.ZERO,
        tail_samples: int = 0,
    ) -> bool:
        """Compute GCC-PHAT over sliding 16384-sample history with non-destructive re-lock hysteresis."""
        ref_energy = float(np.mean(np.square(self._ref_hist, dtype=np.float32)))
        if ref_energy < AecConstants.CORR_MIN_REF_ENERGY:
            return False

        n_fft = AecConstants.CORR_FFT_SIZE
        r_mic = FftEngine.rfft(self._mic_hist, n=n_fft)
        r_ref = FftEngine.rfft(self._ref_hist, n=n_fft)
        cross = r_mic * np.conj(r_ref)
        mag = np.abs(cross)
        floor = AecConstants.GCC_PHAT_MAG_FLOOR_FRAC * float(np.max(mag)) + DspPrimitiveConstants.EPSILON
        weighted = cross / np.maximum(mag, floor)
        cc = FftEngine.irfft(weighted, n=n_fft)

        search_len = min(self._max_delay_samples + 1, cc.shape[0])
        search = cc[:search_len]
        peak_idx = int(np.argmax(search))
        peak_val = float(search[peak_idx])
        if peak_val <= DspPrimitiveConstants.EPSILON:
            return False

        nb = AecConstants.CORR_NEIGHBORHOOD_SAMPLES
        lo = max(0, peak_idx - nb)
        hi = min(search_len, peak_idx + nb + 1)
        sq_sum = float(np.sum(np.square(search))) - float(np.sum(np.square(search[lo:hi])))
        count_other = max(1, search_len - (hi - lo))
        noise_rms = math.sqrt(max(DspPrimitiveConstants.EPSILON, sq_sum / float(count_other)))
        psr = peak_val / noise_rms
        self._psr_score = psr

        min_psr = AecConstants.CORR_RELOCK_MIN_PSR if self._is_locked else AecConstants.CORR_MIN_PSR
        if psr < min_psr:
            return False

        if (
            self._prev_candidate_lag >= 0
            and abs(peak_idx - self._prev_candidate_lag) <= AecConstants.CORR_LOCK_TOLERANCE_SAMPLES
        ):
            self._cand_streak += 1
        else:
            self._cand_streak = 1
        self._prev_candidate_lag = peak_idx

        req_streak = AecConstants.CORR_RELOCK_STREAK if self._is_locked else AecConstants.CORR_INIT_STREAK
        if self._cand_streak >= req_streak:
            new_applied = (
                0
                if peak_idx < AecConstants.ZERO_DELAY_FAST_ZONE_SAMPLES
                else max(0, peak_idx - AecConstants.CORR_PRE_MARGIN_SAMPLES)
            )
            within_active_tail = (
                tail_samples > AecConstants.DELAY_TAIL_GUARD_MARGIN
                and self._applied_delay
                <= peak_idx
                < (self._applied_delay + tail_samples - AecConstants.DELAY_TAIL_GUARD_MARGIN)
            )
            in_tail = within_active_tail and (
                self._is_locked or current_erle_db >= AecConstants.DELAY_RESET_BYPASS_ERLE_DB
            )
            if not in_tail:
                if abs(new_applied - self._applied_delay) > AecConstants.PBFDAF_BLOCK_SIZE:
                    self._delay_jumped = True
                self._applied_delay = new_applied
                self._estimated_lag = peak_idx
            elif not self._is_locked:
                self._estimated_lag = peak_idx
            self._is_locked = True
        return True

    def push_and_align(
        self,
        ref_in: np.ndarray,
        mic_in: np.ndarray,
        aligned_out: np.ndarray,
        manual_ms: float,
        auto_mode: bool,
        current_erle_db: float = DspConstants.ZERO,
        tail_samples: int = 0,
        dtd_active: bool = False,
    ) -> int:
        """Track reference/mic histories and output delay-aligned reference block."""
        n = int(ref_in.shape[0])
        if n <= 0:
            return 0

        hist_len = self._ref_hist.shape[0]
        if n >= hist_len:
            np.copyto(self._ref_hist, ref_in[n - hist_len : n], casting="unsafe")
            np.copyto(self._mic_hist, mic_in[n - hist_len : n], casting="unsafe")
        else:
            keep = hist_len - n
            self._ref_hist[:keep] = self._ref_hist[n:]
            self._ref_hist[keep:] = ref_in[:n]
            self._mic_hist[:keep] = self._mic_hist[n:]
            self._mic_hist[keep:] = mic_in[:n]

        if auto_mode:
            self._block_counter += 1
            if (
                (self._block_counter % AecConstants.CORR_UPDATE_INTERVAL_BLOCKS) == 0
                and not (self._is_locked and dtd_active)
            ):
                self._run_gcc_phat(
                    current_erle_db=current_erle_db,
                    tail_samples=tail_samples,
                )
            target_delay = self._applied_delay if self._is_locked else 0
        else:
            manual_samples = int(
                round((float(manual_ms) / DspConstants.MS_PER_SEC) * float(self._sample_rate))
            )
            target_delay = max(0, min(self._max_delay_samples, manual_samples))
            self._applied_delay = target_delay
            self._estimated_lag = target_delay
            self._is_locked = True

        return self._delay_line.write_and_read(ref_in, aligned_out, delay_samples=target_delay)
