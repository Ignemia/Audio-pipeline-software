"""Partitioned-Block Frequency-Domain Speaker AEC, GCC-PHAT Delay Estimator & Shared-STFT Room Dereverb.

Grounded in docs/dsp_research/acoustic_echo_cancellation.md (Soo & Pang 1990, Ochiai et al. 1977,
Valin 2007 continuous per-bin step, Knapp & Carter 1976 GCC-PHAT, WebRTC AEC3 subtractive RES,
Cohen & Berdugo 2002 MCRA + Habets et al. 2009 LRSV Dereverb, and van Waterschoot & Moonen 2011).
"""

from enum import Enum
import math
from typing import ClassVar
import numpy as np

from src.dsp.base import (
    AudioNode,
    DspBaseConstants,
    IReferenceAwareNode,
    NodeConfigMode,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp.primitives import (
    AudioHopFramer,
    CircularDelayLine,
    DspPrimitiveConstants,
    DspUnitConverter,
    DspValueValidator,
    StftFrameProcessor,
)


class AecDelayMode(Enum):
    """Acoustic delay alignment mode."""

    AUTO = "auto"
    MANUAL = "manual"


class AecOperatingState(Enum):
    """Canonical AEC operating state distinguishing idle loopback from active cancellation."""

    IDLE_NO_REF = "IDLE_NO_REF"
    CONVERGING = "CONVERGING"
    LOCKED = "LOCKED"
    DOUBLE_TALK = "DOUBLE_TALK"

    @classmethod
    def from_runtime_flags(
        cls,
        has_ref: bool,
        locked: bool,
        dtd: bool,
    ) -> "AecOperatingState":
        """Derive honest operating state from active reference, lock status, and double-talk."""
        if not has_ref:
            return cls.IDLE_NO_REF
        if dtd:
            return cls.DOUBLE_TALK
        if locked:
            return cls.LOCKED
        return cls.CONVERGING


class AecConstants:
    """Bounds, filter geometry, thresholds, presets, and messages for EchoCancellationNode."""

    NODE_ID: str = "aec"
    PBFDAF_BLOCK_SIZE: int = 128
    PBFDAF_FFT_SIZE: int = 256
    PBFDAF_BINS: int = 129
    MIN_PARTITIONS: int = 12
    MAX_PARTITIONS: int = 96
    MAX_DELAY_MS: float = 250.0
    MIN_DELAY_MS: float = 0.0
    DEFAULT_TAIL_MS: float = 128.0
    MIN_TAIL_MS: float = 32.0
    MAX_TAIL_MS: float = 256.0
    MIN_STEP_SIZE: float = 0.05
    MAX_STEP_SIZE: float = 0.85
    DEFAULT_STEP_SIZE: float = 0.45
    MIN_DTD_SENS: float = 0.10
    MAX_DTD_SENS: float = 0.90
    DEFAULT_DTD_SENS: float = 0.55
    MIN_RES_DEPTH_DB: float = 0.0
    MAX_RES_DEPTH_DB: float = 36.0
    DEFAULT_RES_DEPTH_DB: float = 18.0
    MIN_GAIN_FLOOR_DB: float = -60.0
    MAX_GAIN_FLOOR_DB: float = -6.0
    DEFAULT_GAIN_FLOOR_DB: float = -24.0
    MIN_AEC_STRENGTH: float = 0.0
    MAX_AEC_STRENGTH: float = 100.0
    DEFAULT_AEC_STRENGTH: float = 75.0
    MIN_DEREVERB_STRENGTH: float = 0.0
    MAX_DEREVERB_STRENGTH: float = 100.0
    DEFAULT_DEREVERB_STRENGTH: float = 45.0
    MIN_RT60_MS: float = 150.0
    MAX_RT60_MS: float = 1200.0
    DEFAULT_RT60_MS: float = 450.0
    MIN_EARLY_REFLECT_MS: float = 20.0
    MAX_EARLY_REFLECT_MS: float = 60.0
    DEFAULT_EARLY_REFLECT_MS: float = 32.0
    DEFAULT_REF_DEVICE: str = "default"

    CORR_WINDOW_SAMPLES: int = 16384
    CORR_FFT_SIZE: int = 32768
    CORR_UPDATE_INTERVAL_BLOCKS: int = 16
    CORR_PRE_MARGIN_SAMPLES: int = 128
    CORR_MIN_PSR: float = 4.5
    CORR_RELOCK_MIN_PSR: float = 5.5
    CORR_INIT_STREAK: int = 2
    CORR_RELOCK_STREAK: int = 3
    CORR_LOCK_TOLERANCE_SAMPLES: int = 24
    CORR_NEIGHBORHOOD_SAMPLES: int = 32
    CORR_MIN_REF_ENERGY: float = 1e-6
    ZERO_DELAY_FAST_ZONE_SAMPLES: int = 512
    DELAY_RESET_BYPASS_ERLE_DB: float = 5.0
    DELAY_TAIL_GUARD_MARGIN: int = 512

    SXX_DECAY: float = 0.78
    NLMS_REG_DELTA: float = 1e-5
    NLMS_REG_FRACTION: float = 0.01
    NLMS_LEAK: float = 1e-4
    NLMS_OVERLAP_COMPENSATION: float = 1.25
    NLMS_MAX_NORM_STEP: float = 0.90
    VALIN_SPEC_SMOOTH: float = 0.70
    VALIN_SPEC_INIT: float = 1e-5
    VALIN_LEAK_INIT: float = 0.25
    VALIN_ETA_MIN: float = 0.04
    VALIN_ETA_MAX: float = 1.0
    VALIN_ETA_UP_SMOOTH: float = 0.96
    VALIN_ETA_DOWN_SMOOTH: float = 0.85
    VALIN_COLD_GAIN_MIN: float = 1.0
    VALIN_COLD_GAIN_MAX: float = 6.0
    VALIN_COLD_PROXY_HALF: float = 0.5
    VALIN_COLD_FLOOR_SCALE: float = 0.08
    VALIN_STEP_SCALE: float = 0.85
    VALIN_MU_MIN_CAP: float = 0.20
    VALIN_MU_STEP_MULT: float = 1.65
    VALIN_SEE_EPS: float = 1e-6
    VALIN_YY_MIN_SUM: float = 1e-5
    VALIN_PROMOTE_STREAK: int = 2
    VALIN_PROMOTE_RATIO: float = 0.95
    ERLE_SMOOTH_DECAY: float = 0.85
    MAX_ERLE_DB: float = 45.0
    DIVERGENCE_RATIO: float = 1.85
    DIVERGENCE_PATIENCE_BLOCKS: int = 4
    SHADOW_PROMOTE_RATIO: float = 0.95
    SHADOW_PROMOTE_MIC_RATIO: float = 0.96
    SHADOW_PROMOTE_STREAK: int = 2
    FG_DIV_RATIO: float = 1.25
    FG_DIV_DECAY: float = 0.25
    DEFAULT_PARTITIONS: int = 48
    DEFAULT_MAX_DELAY_SAMPLES: int = 12000
    GCC_PHAT_MAG_FLOOR_FRAC: float = 1e-4
    ENERGY_ACTIVE_FLOOR: float = 1e-8
    DIV_MIC_FLOOR: float = 1e-5
    DIV_ENERGY_EPS: float = 1e-6
    PROMOTE_ENERGY_EPS: float = 1e-9
    ERLE_IDLE_DECAY: float = 0.98
    DB_POWER_MULT: float = 10.0

    DTD_TAIL_BLOCKS: int = 96
    DTD_HOLD_BLOCKS: int = 10
    DTD_HOLD_ALPHA: float = 0.08
    DTD_MIN_ALPHA: float = 0.0
    DTD_MAX_ALPHA: float = 1.0
    DTD_MIN_REF_ENERGY: float = 1e-7
    DTD_MIN_MIC_ENERGY: float = 1e-5
    DTD_MIN_ECHO_ENERGY: float = 1e-6
    DTD_ENERGY_SMOOTH: float = 0.85
    DTD_CORR_SMOOTH: float = 0.75
    DTD_STAGE2_MIN_ERLE_DB: float = 4.0
    DTD_GEIGEL_BASE: float = 2.6
    DTD_GEIGEL_SLOPE: float = 1.2
    DTD_COLD_START_GAIN_CAP: float = 16.0
    DTD_MAX_PATH_GAIN: float = 25.0
    DTD_PATH_GAIN_UP_SMOOTH: float = 0.55
    DTD_PATH_GAIN_DOWN_SMOOTH: float = 0.94
    DTD_CORR_BASE: float = 0.25
    DTD_CORR_SLOPE: float = 0.40
    DTD_EXCESS_BASE: float = 2.2

    RT60_LN1000: float = 6.907755278982137
    POST_PSD_RING_FRAMES: int = 32
    POST_PSD_SMOOTH: float = 0.72
    POST_GAIN_SMOOTH: float = 0.65
    POST_GAIN_ATTACK: float = 0.72
    POST_GAIN_RELEASE: float = 0.45
    POST_RES_MIN_ECHO_ENERGY: float = 1e-8
    POST_SPEC_SIDE_WEIGHT: float = 0.2
    POST_SPEC_CENTER_WEIGHT: float = 0.6
    RES_POST_PSD_SMOOTH: float = 0.65
    RES_SUB_ERLE_INIT: float = 2.0
    RES_SUB_ERLE_SMOOTH: float = 0.92
    RES_SUB_ERLE_FLOOR: float = 1.5
    RES_SUB_ERLE_MAX: float = 64.0
    RES_ECHO_DOM_MIN_PSD: float = 1e-7
    RES_ECHO_DOM_RATIO: float = 0.5
    POST_RES_BETA_BASE: float = 0.75
    POST_RES_BETA_SPAN: float = 1.15
    DEREVERB_OVER_SUB: float = 0.65
    DEREVERB_FLOOR_SPAN: float = 0.75
    DEREVERB_TELEM_SMOOTH: float = 0.85

    MCRA_SUBWIN_HOPS: int = 100
    MCRA_DELTA: float = 5.0
    MCRA_ALPHA_P: float = 0.20
    MCRA_ALPHA_D: float = 0.85
    MCRA_EXCESS_GAMMA: float = 3.0

    HOWL_PNPR_LINEAR: float = 16.0
    HOWL_PAPR_LINEAR: float = 16.0
    HOWL_STREAK_HOPS: int = 6
    HOWL_MIN_BIN_POWER: float = 1e-6
    HOWL_OUTER_RADIUS: int = 5
    HOWL_INNER_RADIUS: int = 1

    BASIC_MIN_STEP_SIZE: float = 0.10
    BASIC_SPAN_STEP_SIZE: float = 0.45
    BASIC_MAX_RES_DEPTH_DB: float = 22.0
    BASIC_MIN_DTD_SENS: float = 0.45
    BASIC_SPAN_DTD_SENS: float = 0.30

    ZERO_FLOAT: float = 0.0
    UNITY: float = 1.0
    PERCENT_DIVISOR: float = 100.0
    MS_PER_SEC: float = 1000.0
    INITIAL_SCRATCH_CAPACITY: int = 1024

    MSG_INVALID_BOOL: str = "Boolean flag expected for Echo Cancellation parameter"
    MSG_INVALID_REF_DEVICE: str = "Loopback device identifier must be a string"
    MSG_INVALID_TAIL: str = "AEC tail length must be in [32.0, 256.0] ms"
    MSG_INVALID_DELAY_MODE: str = "delayMode must be 'auto' or 'manual'"
    MSG_INVALID_DELAY_MS: str = "manualDelayMs must be in [0.0, 250.0] ms"
    MSG_INVALID_STEP: str = "stepSize must be in [0.05, 0.85]"
    MSG_INVALID_DTD: str = "dtdSensitivity must be in [0.10, 0.90]"
    MSG_INVALID_RES: str = "resDepthDb must be in [0.0, 36.0] dB"
    MSG_INVALID_FLOOR: str = "gainFloorDb must be in [-60.0, -6.0] dBFS"
    MSG_INVALID_STRENGTH: str = "Strength percentage must be in [0.0, 100.0]"
    MSG_INVALID_RT60: str = "roomRt60Ms must be in [150.0, 1200.0] ms"
    MSG_INVALID_EARLY: str = "earlyReflectMs must be in [20.0, 60.0] ms"


class AecParamKeys:
    """Canonical parameter identifiers matching frontend mockup & REST payloads."""

    CANCEL_SPEAKER_LOOP: str = "cancelSpeakerLoop"
    REF_DEVICE: str = "refDevice"
    AEC_STRENGTH: str = "aecStrength"
    TAIL_MS: str = "tailMs"
    DELAY_MODE: str = "delayMode"
    MANUAL_DELAY_MS: str = "manualDelayMs"
    STEP_SIZE: str = "stepSize"
    DTD_SENSITIVITY: str = "dtdSensitivity"
    RES_DEPTH_DB: str = "resDepthDb"
    GAIN_FLOOR_DB: str = "gainFloorDb"
    DEREVERB_ENABLED: str = "dereverbEnabled"
    DEREVERB_STRENGTH: str = "dereverbStrength"
    ROOM_RT60_MS: str = "roomRt60Ms"
    EARLY_REFLECT_MS: str = "earlyReflectMs"
    DIVERGENCE_GUARD: str = "divergenceGuard"


class AecTelemetryKeys:
    """Canonical custom telemetry keys emitted by EchoCancellationNode."""

    LOOPBACK_DBFS: str = "loopback_dbfs"
    LOOPBACK_ACTIVE: str = "loopback_active"
    ESTIMATED_DELAY_MS: str = "estimated_delay_ms"
    DELAY_LOCKED: str = "delay_locked"
    ERLE_DB: str = "erle_db"
    DTD_ACTIVE: str = "dtd_active"
    DEREVERB_REDUCTION_DB: str = "dereverb_reduction_db"
    DIVERGENCE_RESETS: str = "divergence_resets"
    AEC_STATE: str = "aec_state"
    HOWL_BINS_SUPPRESSED: str = "howl_bins_suppressed"


class AecPresetCatalog:
    """Preset macro bundles exposed inside the Echo Cancellation popup."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        "desk_speakers": {
            AecParamKeys.CANCEL_SPEAKER_LOOP: True,
            AecParamKeys.AEC_STRENGTH: 75,
            AecParamKeys.TAIL_MS: 128.0,
            AecParamKeys.DELAY_MODE: AecDelayMode.AUTO.value,
            AecParamKeys.DEREVERB_ENABLED: False,
            AecParamKeys.DEREVERB_STRENGTH: 40,
        },
        "living_room": {
            AecParamKeys.CANCEL_SPEAKER_LOOP: True,
            AecParamKeys.AEC_STRENGTH: 88,
            AecParamKeys.TAIL_MS: 200.0,
            AecParamKeys.DELAY_MODE: AecDelayMode.AUTO.value,
            AecParamKeys.DEREVERB_ENABLED: True,
            AecParamKeys.DEREVERB_STRENGTH: 65,
            AecParamKeys.ROOM_RT60_MS: 650.0,
        },
        "headphone_leak": {
            AecParamKeys.CANCEL_SPEAKER_LOOP: True,
            AecParamKeys.AEC_STRENGTH: 55,
            AecParamKeys.TAIL_MS: 64.0,
            AecParamKeys.DELAY_MODE: AecDelayMode.AUTO.value,
            AecParamKeys.DEREVERB_ENABLED: False,
            AecParamKeys.RES_DEPTH_DB: 12.0,
        },
        "dereverb_only": {
            AecParamKeys.CANCEL_SPEAKER_LOOP: False,
            AecParamKeys.AEC_STRENGTH: 0,
            AecParamKeys.DEREVERB_ENABLED: True,
            AecParamKeys.DEREVERB_STRENGTH: 55,
            AecParamKeys.ROOM_RT60_MS: 500.0,
        },
    }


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
        self._psr_score: float = AecConstants.ZERO_FLOAT
        self.configure(sample_rate)

    def configure(self, sample_rate: int) -> bool:
        """Resize circular delay bounds cleanly for sample_rate."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        self._sample_rate = sr
        self._max_delay_samples = max(
            AecConstants.PBFDAF_BLOCK_SIZE,
            int(round((AecConstants.MAX_DELAY_MS / AecConstants.MS_PER_SEC) * float(sr))),
        )
        self._delay_line.configure(max_delay_samples=self._max_delay_samples)
        self.reset()
        return True

    def reset(self) -> bool:
        """Clear correlation history and unlock delay estimate."""
        self._delay_line.reset()
        self._ref_hist.fill(AecConstants.ZERO_FLOAT)
        self._mic_hist.fill(AecConstants.ZERO_FLOAT)
        self._block_counter = 0
        self._estimated_lag = 0
        self._applied_delay = 0
        self._prev_candidate_lag = -1
        self._cand_streak = 0
        self._is_locked = False
        self._delay_jumped = False
        self._psr_score = AecConstants.ZERO_FLOAT
        return True

    def consume_delay_jump(self) -> bool:
        """Return True once if auto delay jumped > 1 block on lock acquisition."""
        if self._delay_jumped:
            self._delay_jumped = False
            return True
        return False

    def get_estimated_delay_ms(self) -> float:
        """Return raw GCC-PHAT estimated bulk delay in milliseconds."""
        return (float(self._estimated_lag) * AecConstants.MS_PER_SEC) / float(self._sample_rate)

    def get_applied_delay_samples(self) -> int:
        """Return delay currently applied to reference before PBFDAF."""
        return self._applied_delay

    def is_locked(self) -> bool:
        """Return True once consecutive GCC-PHAT peaks agree cleanly."""
        return self._is_locked

    def _run_gcc_phat(
        self,
        current_erle_db: float = AecConstants.ZERO_FLOAT,
        tail_samples: int = 0,
    ) -> bool:
        """Compute GCC-PHAT over sliding 16384-sample history with non-destructive re-lock hysteresis."""
        ref_energy = float(np.mean(np.square(self._ref_hist, dtype=np.float32)))
        if ref_energy < AecConstants.CORR_MIN_REF_ENERGY:
            return False

        n_fft = AecConstants.CORR_FFT_SIZE
        r_mic = np.fft.rfft(self._mic_hist, n=n_fft)
        r_ref = np.fft.rfft(self._ref_hist, n=n_fft)
        cross = r_mic * np.conj(r_ref)
        mag = np.abs(cross)
        floor = AecConstants.GCC_PHAT_MAG_FLOOR_FRAC * float(np.max(mag)) + DspPrimitiveConstants.EPSILON
        weighted = cross / np.maximum(mag, floor)
        cc = np.fft.irfft(weighted, n=n_fft)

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
        current_erle_db: float = AecConstants.ZERO_FLOAT,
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
                round((float(manual_ms) / AecConstants.MS_PER_SEC) * float(self._sample_rate))
            )
            target_delay = max(0, min(self._max_delay_samples, manual_samples))
            self._applied_delay = target_delay
            self._estimated_lag = target_delay
            self._is_locked = True

        return self._delay_line.write_and_read(ref_in, aligned_out, delay_samples=target_delay)


class DoubleTalkDetector:
    """Combines Geigel tail-max energy ratio and un-gated echo/ref coherence to protect speech cleanly."""

    def __init__(self, sensitivity: float = AecConstants.DEFAULT_DTD_SENS) -> None:
        self._sensitivity: float = float(sensitivity)
        self._ref_tail_window: np.ndarray = np.zeros(AecConstants.DTD_TAIL_BLOCKS, dtype=np.float32)
        self._tail_head: int = 0
        self._mic_energy_smooth: float = AecConstants.ZERO_FLOAT
        self._echo_energy_smooth: float = AecConstants.ZERO_FLOAT
        self._corr_smooth: float = AecConstants.UNITY
        self._path_gain_est: float = AecConstants.UNITY
        self._hold_blocks: int = 0
        self._is_dtd: bool = False
        self._alpha_dtd: float = AecConstants.DTD_MAX_ALPHA

    def set_sensitivity(self, sensitivity: float) -> bool:
        """Set double-talk protection sensitivity in [0.10, 0.90]."""
        self._sensitivity = max(
            AecConstants.MIN_DTD_SENS,
            min(AecConstants.MAX_DTD_SENS, float(sensitivity)),
        )
        return True

    def is_double_talk(self) -> bool:
        """Return True when near-end vocal talk was detected over speaker echo."""
        return self._is_dtd

    def get_path_gain_estimate(self) -> float:
        """Return tracked acoustic + input-trim echo-path power gain (>= 1.0)."""
        return self._path_gain_est

    def reset(self) -> bool:
        """Reset energy trackers, adaptive path gain, and hold counter."""
        self._ref_tail_window.fill(AecConstants.ZERO_FLOAT)
        self._tail_head = 0
        self._mic_energy_smooth = AecConstants.ZERO_FLOAT
        self._echo_energy_smooth = AecConstants.ZERO_FLOAT
        self._corr_smooth = AecConstants.UNITY
        self._path_gain_est = AecConstants.UNITY
        self._hold_blocks = 0
        self._is_dtd = False
        self._alpha_dtd = AecConstants.DTD_MAX_ALPHA
        return True

    def evaluate(
        self,
        mic_blk: np.ndarray,
        ref_blk: np.ndarray,
        echo_est_blk: np.ndarray,
        has_ref: bool,
        erle_db: float = AecConstants.ZERO_FLOAT,
    ) -> float:
        """Compute adaptation scaling alpha_dtd in [0.0, 1.0] with gain-invariant echo tracking."""
        n_spl = float(max(1, int(mic_blk.shape[0])))
        e_mic = float(np.mean(np.square(mic_blk, dtype=np.float32)))
        e_ref = float(np.mean(np.square(ref_blk, dtype=np.float32)))
        e_echo = float(np.mean(np.square(echo_est_blk, dtype=np.float32)))

        self._tail_head = (self._tail_head + 1) % int(self._ref_tail_window.shape[0])
        self._ref_tail_window[self._tail_head] = e_ref
        max_ref_tail = float(np.max(self._ref_tail_window))
        e_smooth = AecConstants.DTD_ENERGY_SMOOTH
        one_minus_e = AecConstants.UNITY - e_smooth
        self._mic_energy_smooth = e_smooth * self._mic_energy_smooth + one_minus_e * e_mic
        self._echo_energy_smooth = e_smooth * self._echo_energy_smooth + one_minus_e * e_echo

        if not has_ref or max_ref_tail < AecConstants.DTD_MIN_REF_ENERGY:
            self._is_dtd = False
            self._hold_blocks = 0
            self._alpha_dtd = AecConstants.DTD_MIN_ALPHA
            return self._alpha_dtd

        # Stage 1: Gain-adaptive Geigel excess ratio over full 256 ms speaker delay tail.
        # Only during true cold-start (before foreground has any learned echo energy) allow
        # generous acoustic+trim gain headroom so +5..+10 dB mic trim never freezes shadow AEC.
        _ = erle_db
        geigel_gain_cap = AecConstants.DTD_GEIGEL_BASE - AecConstants.DTD_GEIGEL_SLOPE * self._sensitivity
        has_learned_echo = self._echo_energy_smooth > AecConstants.DTD_MIN_ECHO_ENERGY
        effective_geigel_cap = geigel_gain_cap * self._path_gain_est
        if not has_learned_echo:
            effective_geigel_cap = max(effective_geigel_cap, AecConstants.DTD_COLD_START_GAIN_CAP)
        dtd_trigger = e_mic > effective_geigel_cap * max_ref_tail

        # Stage 2: Gain-invariant echo coherence + adaptive acoustic path gain tracking
        if has_learned_echo and e_mic > AecConstants.DTD_MIN_MIC_ENERGY:
            denom = math.sqrt(e_mic * max(e_echo, DspPrimitiveConstants.EPSILON)) + DspPrimitiveConstants.EPSILON
            inst_corr = abs(float(np.dot(mic_blk, echo_est_blk))) / (denom * n_spl)
            c_smooth = AecConstants.DTD_CORR_SMOOTH
            self._corr_smooth = c_smooth * self._corr_smooth + (AecConstants.UNITY - c_smooth) * min(
                AecConstants.UNITY, inst_corr
            )
            min_corr = AecConstants.DTD_CORR_BASE + AecConstants.DTD_CORR_SLOPE * self._sensitivity
            excess_ratio = AecConstants.DTD_EXCESS_BASE - self._sensitivity
            echo_dominated = (
                inst_corr >= min_corr
                and self._mic_energy_smooth <= excess_ratio * self._echo_energy_smooth
            )
            if echo_dominated:
                inst_path_gain = self._echo_energy_smooth / max(
                    max_ref_tail,
                    AecConstants.DTD_MIN_REF_ENERGY,
                )
                clamped_gain = max(
                    AecConstants.UNITY,
                    min(AecConstants.DTD_MAX_PATH_GAIN, inst_path_gain),
                )
                p_s = (
                    AecConstants.DTD_PATH_GAIN_UP_SMOOTH
                    if clamped_gain > self._path_gain_est
                    else AecConstants.DTD_PATH_GAIN_DOWN_SMOOTH
                )
                self._path_gain_est = p_s * self._path_gain_est + (AecConstants.UNITY - p_s) * clamped_gain
                # Correlated echo explains mic energy -> do not let raw Geigel cap freeze adaptation
                dtd_trigger = False
            elif (
                not dtd_trigger
                and self._mic_energy_smooth > excess_ratio * self._echo_energy_smooth
                and self._corr_smooth < min_corr
            ):
                dtd_trigger = True

        if dtd_trigger:
            self._hold_blocks = AecConstants.DTD_HOLD_BLOCKS
            self._is_dtd = True
            self._alpha_dtd = AecConstants.DTD_MIN_ALPHA
        elif self._hold_blocks > 0:
            self._hold_blocks -= 1
            self._is_dtd = True
            self._alpha_dtd = AecConstants.DTD_HOLD_ALPHA
        else:
            self._is_dtd = False
            self._alpha_dtd = AecConstants.DTD_MAX_ALPHA

        return self._alpha_dtd


class PbfdafEchoCanceller:
    """Dual-filter (shadow/foreground) 50% overlap-save PBFDAF NLMS with non-amplifying guard."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        tail_ms: float = AecConstants.DEFAULT_TAIL_MS,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._tail_ms: float = tail_ms
        default_p = AecConstants.DEFAULT_PARTITIONS
        self._partitions: int = default_p
        self._x_hist: np.ndarray = np.zeros((default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
        self._weights: np.ndarray = np.zeros((default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
        self._w_shadow: np.ndarray = np.zeros((default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
        self._sxx: np.ndarray = np.ones(AecConstants.PBFDAF_BINS, dtype=np.float32) * AecConstants.NLMS_REG_DELTA
        self._see: np.ndarray = np.ones(AecConstants.PBFDAF_BINS, dtype=np.float32) * AecConstants.VALIN_SPEC_INIT
        self._syy: np.ndarray = np.ones(AecConstants.PBFDAF_BINS, dtype=np.float32) * AecConstants.VALIN_SPEC_INIT
        self._leak_est: float = AecConstants.VALIN_LEAK_INIT
        self._ref_overlap: np.ndarray = np.zeros(AecConstants.PBFDAF_FFT_SIZE, dtype=np.float32)
        self._err_padded: np.ndarray = np.zeros(AecConstants.PBFDAF_FFT_SIZE, dtype=np.float32)
        self._x_head: int = 0
        self._mic_energy_erle: float = DspPrimitiveConstants.EPSILON
        self._err_energy_erle: float = DspPrimitiveConstants.EPSILON
        self._bg_err_smooth: float = DspPrimitiveConstants.EPSILON
        self._erle_db: float = AecConstants.ZERO_FLOAT
        self._divergence_streak: int = 0
        self._promote_streak: int = 0
        self._divergence_resets: int = 0
        self.configure(sample_rate=sample_rate, tail_ms=tail_ms)

    def configure(self, sample_rate: int, tail_ms: float) -> bool:
        """Compute partition count P for tail_ms cleanly and preserve compatible partitions."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        t_ms = max(AecConstants.MIN_TAIL_MS, min(AecConstants.MAX_TAIL_MS, float(tail_ms)))
        samples_per_ms = float(sr) / AecConstants.MS_PER_SEC
        needed = int(math.ceil((t_ms * samples_per_ms) / float(AecConstants.PBFDAF_BLOCK_SIZE)))
        new_p = max(AecConstants.MIN_PARTITIONS, min(AecConstants.MAX_PARTITIONS, needed))
        self._sample_rate = sr
        self._tail_ms = t_ms

        if new_p != self._partitions:
            old_w = self._weights
            old_ws = self._w_shadow
            old_x = self._x_hist
            new_w = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
            new_ws = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
            new_x = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
            keep_p = min(new_p, old_w.shape[0])
            new_w[:keep_p] = old_w[:keep_p]
            new_ws[:keep_p] = old_ws[:keep_p]
            for p_idx in range(min(new_p, old_x.shape[0])):
                src_idx = (self._x_head - p_idx) % old_x.shape[0]
                new_x[(-p_idx) % new_p] = old_x[src_idx]
            self._partitions = new_p
            self._weights = new_w
            self._w_shadow = new_ws
            self._x_hist = new_x
            self._x_head = 0
        return True

    def get_partitions(self) -> int:
        """Return active partition count P."""
        return self._partitions

    def get_erle_db(self) -> float:
        """Return smoothed Echo Return Loss Enhancement in dB."""
        return self._erle_db

    def get_divergence_resets(self) -> int:
        """Return cumulative divergence guard recovery count."""
        return self._divergence_resets

    def reset(self) -> bool:
        """Clear frequency-domain histories, dual adaptive weights, and ERLE telemetry."""
        self._x_hist.fill(0.0)
        self._weights.fill(0.0)
        self._w_shadow.fill(0.0)
        self._sxx.fill(AecConstants.NLMS_REG_DELTA)
        self._see.fill(AecConstants.VALIN_SPEC_INIT)
        self._syy.fill(AecConstants.VALIN_SPEC_INIT)
        self._leak_est = AecConstants.VALIN_LEAK_INIT
        self._ref_overlap.fill(AecConstants.ZERO_FLOAT)
        self._err_padded.fill(AecConstants.ZERO_FLOAT)
        self._x_head = 0
        self._mic_energy_erle = DspPrimitiveConstants.EPSILON
        self._err_energy_erle = DspPrimitiveConstants.EPSILON
        self._bg_err_smooth = DspPrimitiveConstants.EPSILON
        self._erle_db = AecConstants.ZERO_FLOAT
        self._divergence_streak = 0
        self._promote_streak = 0
        return True

    def _process_128_frame(
        self,
        mic_128: np.ndarray,
        ref_128: np.ndarray,
        step_size: float,
        alpha_dtd: float,
        divergence_guard: bool,
        err_out: np.ndarray,
        echo_out: np.ndarray,
        dtd: DoubleTalkDetector | None = None,
        has_ref: bool = True,
    ) -> float:
        """Process one exact 128-sample frame through dual-filter shadow/foreground MDF AEC."""
        blk = AecConstants.PBFDAF_BLOCK_SIZE
        n_fft = AecConstants.PBFDAF_FFT_SIZE
        p_count = self._partitions

        # Shift 50% overlap input frame and store newest spectrum at circular head
        self._ref_overlap[:blk] = self._ref_overlap[blk:]
        self._ref_overlap[blk:] = ref_128[:blk]
        x_spec = np.fft.rfft(self._ref_overlap, n=n_fft).astype(np.complex64, copy=False)

        self._x_head = (self._x_head + 1) % p_count
        self._x_hist[self._x_head] = x_spec

        # Partition indices ordered newest -> oldest cleanly
        indices = (self._x_head - np.arange(p_count)) % p_count
        x_ordered = self._x_hist[indices]

        echo_fg_spec = np.sum(self._weights * x_ordered, axis=0)
        echo_bg_spec = np.sum(self._w_shadow * x_ordered, axis=0)
        echo_fg = np.fft.irfft(echo_fg_spec, n=n_fft)[blk:].astype(np.float32, copy=False)
        echo_bg = np.fft.irfft(echo_bg_spec, n=n_fft)[blk:].astype(np.float32, copy=False)

        if dtd is not None:
            # Evaluate DTD using sample-exact current-hop echo_fg (zero 128-sample lag bias)
            alpha_dtd = dtd.evaluate(
                mic_blk=mic_128[:blk],
                ref_blk=ref_128[:blk],
                echo_est_blk=echo_fg,
                has_ref=has_ref,
                erle_db=self._erle_db,
            )

        err_fg = mic_128[:blk] - echo_fg
        err_bg = mic_128[:blk] - echo_bg

        e_mic = float(np.mean(np.square(mic_128[:blk], dtype=np.float32)))
        e_ref = float(np.mean(np.square(ref_128[:blk], dtype=np.float32)))
        e_err_fg = float(np.mean(np.square(err_fg, dtype=np.float32)))
        e_err_bg = float(np.mean(np.square(err_bg, dtype=np.float32)))

        d = AecConstants.ERLE_SMOOTH_DECAY
        one_minus_d = AecConstants.UNITY - d
        if e_ref > AecConstants.DTD_MIN_REF_ENERGY and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR:
            self._mic_energy_erle = d * self._mic_energy_erle + one_minus_d * e_mic
            self._err_energy_erle = d * self._err_energy_erle + one_minus_d * e_err_fg
            self._bg_err_smooth = d * self._bg_err_smooth + one_minus_d * e_err_bg

        # Divergence guard monitors smoothed shadow energy separately before any promotion
        if (
            divergence_guard
            and e_ref > AecConstants.DTD_MIN_REF_ENERGY
            and self._mic_energy_erle > AecConstants.DIV_MIC_FLOOR
            and self._bg_err_smooth
            > AecConstants.DIVERGENCE_RATIO * self._mic_energy_erle + AecConstants.DIV_ENERGY_EPS
        ):
            self._divergence_streak += 1
            if self._divergence_streak >= AecConstants.DIVERGENCE_PATIENCE_BLOCKS:
                np.copyto(self._w_shadow, self._weights)
                self._bg_err_smooth = self._err_energy_erle
                self._divergence_resets += 1
                self._divergence_streak = 0
                self._promote_streak = 0
                err_bg = err_fg
                e_err_bg = e_err_fg
        else:
            self._divergence_streak = 0

        if (
            divergence_guard
            and self._fg_diverged(e_ref, e_err_fg, e_mic)
        ):
            self._weights *= np.float32(AecConstants.FG_DIV_DECAY)

        # Adapt strictly on shadow filter using Valin (2007) continuous per-bin error-normalized NLMS
        inst_pow = np.sum(np.real(x_ordered * np.conj(x_ordered)), axis=0).astype(np.float32, copy=False)
        self._sxx = (
            AecConstants.SXX_DECAY * self._sxx
            + (AecConstants.UNITY - AecConstants.SXX_DECAY) * inst_pow
        )

        mu_cap = (
            min(
                AecConstants.MAX_STEP_SIZE,
                max(
                    AecConstants.VALIN_MU_MIN_CAP,
                    float(step_size) * AecConstants.VALIN_MU_STEP_MULT,
                ),
            )
            if float(step_size) > AecConstants.ZERO_FLOAT
            else AecConstants.ZERO_FLOAT
        )
        if alpha_dtd <= AecConstants.ZERO_FLOAT and dtd is None:
            mu_cap = AecConstants.ZERO_FLOAT
        if (
            mu_cap > AecConstants.ZERO_FLOAT
            and has_ref
            and e_ref > AecConstants.DTD_MIN_REF_ENERGY
            and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
        ):
            self._err_padded[:blk] = AecConstants.ZERO_FLOAT
            self._err_padded[blk:] = err_bg
            err_spec = np.fft.rfft(self._err_padded, n=n_fft).astype(np.complex64, copy=False)
            inst_see = np.real(err_spec * np.conj(err_spec)).astype(np.float32, copy=False)
            inst_syy = np.real(echo_bg_spec * np.conj(echo_bg_spec)).astype(np.float32, copy=False)
            s_v = AecConstants.VALIN_SPEC_SMOOTH
            one_minus_v = AecConstants.UNITY - s_v
            self._see = s_v * self._see + one_minus_v * inst_see
            self._syy = s_v * self._syy + one_minus_v * inst_syy

            yy_tot = float(np.sum(self._syy))
            ee_tot = float(np.sum(self._see))
            if yy_tot > AecConstants.VALIN_YY_MIN_SUM:
                inst_eta = min(
                    AecConstants.VALIN_ETA_MAX,
                    max(
                        AecConstants.VALIN_ETA_MIN,
                        ee_tot / (yy_tot + DspPrimitiveConstants.EPSILON),
                    ),
                )
                a_eta = (
                    AecConstants.VALIN_ETA_UP_SMOOTH
                    if inst_eta > self._leak_est
                    else AecConstants.VALIN_ETA_DOWN_SMOOTH
                )
                self._leak_est = a_eta * self._leak_est + (AecConstants.UNITY - a_eta) * inst_eta

            g_cold = (
                max(
                    AecConstants.VALIN_COLD_GAIN_MIN,
                    min(AecConstants.VALIN_COLD_GAIN_MAX, dtd.get_path_gain_estimate()),
                )
                if dtd is not None
                else AecConstants.VALIN_COLD_GAIN_MIN
            )
            echo_pow_proxy = np.maximum(
                self._syy,
                (inst_pow / float(p_count)) * (AecConstants.VALIN_COLD_PROXY_HALF * g_cold),
            )
            res_echo_est = (
                self._leak_est * echo_pow_proxy
                + AecConstants.VALIN_COLD_FLOOR_SCALE * (self._sxx / float(p_count))
            )
            mu_k = np.minimum(
                mu_cap,
                AecConstants.VALIN_STEP_SCALE
                * res_echo_est
                / (np.maximum(inst_see, self._see) + AecConstants.VALIN_SEE_EPS),
            ).astype(np.float32, copy=False)

            reg_floor = max(
                AecConstants.NLMS_REG_DELTA,
                AecConstants.NLMS_REG_FRACTION * float(np.mean(self._sxx)),
            )
            norm_step = (mu_k / (self._sxx + reg_floor)).astype(np.float32, copy=False)
            weighted_err = err_spec * norm_step
            self._w_shadow *= np.float32(AecConstants.UNITY - AecConstants.NLMS_LEAK)
            self._w_shadow += np.conj(x_ordered) * weighted_err[np.newaxis, :]

            # Batched time-domain gradient constraint keeps all shadow partitions strictly linear
            w_time = np.fft.irfft(self._w_shadow, n=n_fft, axis=1)
            w_time[:, blk:] = AecConstants.ZERO_FLOAT
            self._w_shadow = np.fft.rfft(w_time, n=n_fft, axis=1).astype(np.complex64, copy=False)

        # Promote shadow weights to foreground only when consistently reducing error below raw mic
        if (
            e_ref > AecConstants.DTD_MIN_REF_ENERGY
            and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
            and e_err_bg < e_mic
            and self._bg_err_smooth < AecConstants.SHADOW_PROMOTE_MIC_RATIO * self._mic_energy_erle
            and self._bg_err_smooth
            <= AecConstants.SHADOW_PROMOTE_RATIO * self._err_energy_erle + AecConstants.PROMOTE_ENERGY_EPS
        ):
            self._promote_streak += 1
            if self._promote_streak >= AecConstants.SHADOW_PROMOTE_STREAK:
                np.copyto(self._weights, self._w_shadow)
                self._err_energy_erle = self._bg_err_smooth
                echo_fg = echo_bg
                err_fg = err_bg
                e_err_fg = e_err_bg
                self._promote_streak = 0
        else:
            self._promote_streak = 0

        # Non-amplifying orthogonal projection guard: guarantee output energy <= input energy per frame
        if e_err_fg > e_mic:
            echo_pow = float(np.dot(echo_fg, echo_fg))
            if echo_pow > DspPrimitiveConstants.EPSILON:
                beta = float(np.dot(mic_128[:blk], echo_fg)) / echo_pow
                beta = max(AecConstants.ZERO_FLOAT, min(AecConstants.UNITY, beta))
            else:
                beta = AecConstants.ZERO_FLOAT
            if beta <= AecConstants.ZERO_FLOAT:
                np.copyto(err_out[:blk], mic_128[:blk], casting="unsafe")
                echo_out[:blk] = AecConstants.ZERO_FLOAT
                e_err_fg = e_mic
            else:
                scaled_echo = (echo_fg * np.float32(beta)).astype(np.float32, copy=False)
                np.subtract(mic_128[:blk], scaled_echo, out=err_out[:blk])
                np.copyto(echo_out[:blk], scaled_echo, casting="unsafe")
                e_err_fg = float(np.mean(np.square(err_out[:blk], dtype=np.float32)))
        else:
            np.copyto(err_out[:blk], err_fg, casting="unsafe")
            np.copyto(echo_out[:blk], echo_fg, casting="unsafe")

        if e_ref > AecConstants.DTD_MIN_REF_ENERGY and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR:
            ratio = self._mic_energy_erle / max(self._err_energy_erle, DspPrimitiveConstants.EPSILON)
            erle = max(
                AecConstants.ZERO_FLOAT,
                AecConstants.DB_POWER_MULT * math.log10(max(AecConstants.UNITY, ratio)),
            )
            self._erle_db = min(AecConstants.MAX_ERLE_DB, erle)
        else:
            self._erle_db *= AecConstants.ERLE_IDLE_DECAY
        return self._erle_db

    def _fg_diverged(self, e_ref: float, e_err_fg: float, e_mic: float) -> bool:
        """Return True if foreground filter itself begins injecting energy above raw mic."""
        return (
            e_ref > AecConstants.DTD_MIN_REF_ENERGY
            and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
            and (
                e_err_fg > AecConstants.FG_DIV_RATIO * e_mic + AecConstants.DIV_ENERGY_EPS
                or self._err_energy_erle
                > AecConstants.FG_DIV_RATIO * self._mic_energy_erle + AecConstants.DIV_ENERGY_EPS
            )
        )

    def process_block(
        self,
        mic_blk: np.ndarray,
        aligned_ref: np.ndarray,
        step_size: float,
        alpha_dtd: float,
        divergence_guard: bool,
        err_out: np.ndarray,
        echo_out: np.ndarray,
        dtd: DoubleTalkDetector | None = None,
        has_ref: bool = True,
    ) -> float:
        """Run PBFDAF across arbitrary multiples/sub-multiples of 128 samples cleanly."""
        n = int(mic_blk.shape[0])
        blk = AecConstants.PBFDAF_BLOCK_SIZE
        if n == blk:
            return self._process_128_frame(
                mic_blk,
                aligned_ref,
                step_size,
                alpha_dtd,
                divergence_guard,
                err_out,
                echo_out,
                dtd=dtd,
                has_ref=has_ref,
            )

        offset = 0
        last_erle = self._erle_db
        while offset + blk <= n:
            last_erle = self._process_128_frame(
                mic_blk[offset : offset + blk],
                aligned_ref[offset : offset + blk],
                step_size,
                alpha_dtd,
                divergence_guard,
                err_out[offset : offset + blk],
                echo_out[offset : offset + blk],
                dtd=dtd,
                has_ref=has_ref,
            )
            offset += blk
        if offset < n:
            np.copyto(err_out[offset:n], mic_blk[offset:n], casting="unsafe")
            echo_out[offset:n] = AecConstants.ZERO_FLOAT
        return last_erle


class StationaryPsdTracker:
    """Cohen & Berdugo (2002) MCRA stationary noise PSD tracker extracting transient reverb excess."""

    def __init__(self, bins: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE // 2 + 1) -> None:
        self._bins: int = max(3, int(bins))
        self._mcra_smin: np.ndarray = np.zeros(self._bins, dtype=np.float32)
        self._mcra_stmp: np.ndarray = np.zeros(self._bins, dtype=np.float32)
        self._mcra_p: np.ndarray = np.zeros(self._bins, dtype=np.float32)
        self._noise_psd: np.ndarray = np.zeros(self._bins, dtype=np.float32)
        self._cnt: int = 0
        self._primed: bool = False
        self.configure(self._bins)

    def configure(self, bins: int) -> bool:
        """Resize MCRA spectral buffers cleanly for bin count."""
        b = max(3, int(bins))
        if b != self._bins:
            self._bins = b
            self._mcra_smin = np.zeros(b, dtype=np.float32)
            self._mcra_stmp = np.zeros(b, dtype=np.float32)
            self._mcra_p = np.zeros(b, dtype=np.float32)
            self._noise_psd = np.zeros(b, dtype=np.float32)
        return self.reset()

    def get_stationary_psd(self) -> np.ndarray:
        """Return current tracked stationary noise PSD vector."""
        return self._noise_psd

    def reset(self) -> bool:
        """Clear MCRA minimum statistics and stationary noise PSD estimate."""
        self._mcra_smin.fill(AecConstants.ZERO_FLOAT)
        self._mcra_stmp.fill(AecConstants.ZERO_FLOAT)
        self._mcra_p.fill(AecConstants.ZERO_FLOAT)
        self._noise_psd.fill(AecConstants.ZERO_FLOAT)
        self._cnt = 0
        self._primed = False
        return True

    def update_and_extract_transient(
        self,
        psd_smooth: np.ndarray,
        transient_out: np.ndarray,
    ) -> float:
        """Update MCRA stationary noise floor and write Habets transient excess into transient_out."""
        b = self._bins
        psd_v = psd_smooth[:b]
        if not self._primed:
            np.copyto(self._noise_psd, psd_v, casting="unsafe")
            np.copyto(self._mcra_smin, psd_v, casting="unsafe")
            np.copyto(self._mcra_stmp, psd_v, casting="unsafe")
            self._primed = True
        else:
            self._cnt += 1
            if self._cnt >= AecConstants.MCRA_SUBWIN_HOPS:
                np.minimum(self._mcra_stmp, psd_v, out=self._mcra_smin)
                np.copyto(self._mcra_stmp, psd_v, casting="unsafe")
                self._cnt = 0
            else:
                np.minimum(self._mcra_smin, psd_v, out=self._mcra_smin)
                np.minimum(self._mcra_stmp, psd_v, out=self._mcra_stmp)

            sr_ratio = psd_v / (self._mcra_smin + DspPrimitiveConstants.EPSILON)
            indicator = (sr_ratio > AecConstants.MCRA_DELTA).astype(np.float32, copy=False)
            ap = AecConstants.MCRA_ALPHA_P
            self._mcra_p = ap * self._mcra_p + (AecConstants.UNITY - ap) * indicator
            alpha_d = (
                AecConstants.MCRA_ALPHA_D
                + (AecConstants.UNITY - AecConstants.MCRA_ALPHA_D) * self._mcra_p
            )
            self._noise_psd = alpha_d * self._noise_psd + (AecConstants.UNITY - alpha_d) * psd_v

        np.subtract(psd_v, np.float32(AecConstants.MCRA_EXCESS_GAMMA) * self._noise_psd, out=transient_out[:b])
        np.maximum(transient_out[:b], AecConstants.ZERO_FLOAT, out=transient_out[:b])
        return float(np.sum(transient_out[:b]))


class ClosedLoopHowlSuppressor:
    """DTD-gated van Waterschoot & Moonen (2011) PNPR + PAPR + IPMP narrowband feedback suppressor."""

    def __init__(self, bins: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE // 2 + 1) -> None:
        self._bins: int = max(3, int(bins))
        self._streak: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._cs_buf: np.ndarray = np.zeros(self._bins + 1, dtype=np.float64)
        self._lo: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._hi: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._in_lo: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._in_hi: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._nb_cnt: np.ndarray = np.ones(self._bins, dtype=np.float32)
        self._howl_bins_attenuated: int = 0
        self.configure(self._bins)

    def configure(self, bins: int) -> bool:
        """Pre-allocate cumulative-sum index bounds and zero persistence streaks."""
        b = max(3, int(bins))
        self._bins = b
        self._streak = np.zeros(b, dtype=np.int32)
        self._cs_buf = np.zeros(b + 1, dtype=np.float64)
        idx_k = np.arange(b, dtype=np.int32)
        self._lo = np.maximum(0, idx_k - AecConstants.HOWL_OUTER_RADIUS)
        self._hi = np.minimum(b, idx_k + AecConstants.HOWL_OUTER_RADIUS + 1)
        self._in_lo = np.maximum(0, idx_k - AecConstants.HOWL_INNER_RADIUS)
        self._in_hi = np.minimum(b, idx_k + AecConstants.HOWL_INNER_RADIUS + 1)
        self._nb_cnt = np.maximum(
            1,
            (self._hi - self._lo) - (self._in_hi - self._in_lo),
        ).astype(np.float32)
        self._howl_bins_attenuated = 0
        return True

    def get_howl_bins_attenuated(self) -> int:
        """Return count of spectral bins actively notched on the latest hop."""
        return self._howl_bins_attenuated

    def reset(self) -> bool:
        """Reset all per-bin feedback persistence counters."""
        self._streak.fill(0)
        self._cs_buf.fill(AecConstants.ZERO_FLOAT)
        self._howl_bins_attenuated = 0
        return True

    def compute_gain(
        self,
        psd_raw: np.ndarray,
        has_ref: bool,
        dtd_active: bool,
        gain_floor: float,
        out_gain: np.ndarray,
    ) -> int:
        """Compute per-bin howl notch gain into out_gain[:bins] only when not speaking."""
        b = self._bins
        out_gain[:b].fill(AecConstants.UNITY)
        if not has_ref or dtd_active:
            self._streak = np.maximum(0, self._streak - 1)
            self._howl_bins_attenuated = 0
            return 0

        p_view = psd_raw[:b]
        frame_avg = float(np.mean(p_view)) + DspPrimitiveConstants.EPSILON
        self._cs_buf[0] = AecConstants.ZERO_FLOAT
        np.cumsum(p_view, dtype=np.float64, out=self._cs_buf[1:])

        nb_sum = (self._cs_buf[self._hi] - self._cs_buf[self._lo]) - (
            self._cs_buf[self._in_hi] - self._cs_buf[self._in_lo]
        )
        nb_mean = (nb_sum / self._nb_cnt).astype(np.float32, copy=False) + DspPrimitiveConstants.EPSILON
        pnpr = p_view / nb_mean
        papr = p_view / frame_avg
        is_howl = (
            (pnpr > AecConstants.HOWL_PNPR_LINEAR)
            & (papr > AecConstants.HOWL_PAPR_LINEAR)
            & (p_view > AecConstants.HOWL_MIN_BIN_POWER)
        )
        self._streak = np.where(is_howl, self._streak + 1, np.maximum(0, self._streak - 1))
        active = self._streak >= AecConstants.HOWL_STREAK_HOPS
        count = int(np.count_nonzero(active))
        self._howl_bins_attenuated = count
        if count > 0:
            notch = np.maximum(
                np.float32(gain_floor),
                np.float32(AecConstants.UNITY) / np.sqrt(np.maximum(np.float32(AecConstants.UNITY), pnpr)),
            )
            np.copyto(out_gain[:b], notch, where=active)
        return count


class SpectralPostFilterService:
    """Combines WebRTC subtractive Wiener RES, MCRA Habets Dereverb & Howl Guard in one 512/128 STFT."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        self._sample_rate: int = sample_rate
        self._err_stft: StftFrameProcessor = StftFrameProcessor(
            fft_size=DspPrimitiveConstants.DEFAULT_STFT_SIZE,
            hop_size=DspPrimitiveConstants.DEFAULT_STFT_HOP,
        )
        self._echo_stft: StftFrameProcessor = StftFrameProcessor(
            fft_size=DspPrimitiveConstants.DEFAULT_STFT_SIZE,
            hop_size=DspPrimitiveConstants.DEFAULT_STFT_HOP,
        )
        bins = DspPrimitiveConstants.DEFAULT_STFT_SIZE // 2 + 1
        self._bins: int = bins
        self._psd_ring: np.ndarray = np.zeros((AecConstants.POST_PSD_RING_FRAMES, bins), dtype=np.float32)
        self._ring_head: int = 0
        self._reverb_psd: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._psd_err_smooth: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._psd_echo_smooth: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._psd_transient: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._psd_tmp: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._sub_erle: np.ndarray = np.ones(bins, dtype=np.float32) * AecConstants.RES_SUB_ERLE_INIT
        self._g_total: np.ndarray = np.ones(bins, dtype=np.float32)
        self._g_term: np.ndarray = np.ones(bins, dtype=np.float32)
        self._g_howl: np.ndarray = np.ones(bins, dtype=np.float32)
        self._gain_smooth: np.ndarray = np.ones(bins, dtype=np.float32)
        self._stat_tracker: StationaryPsdTracker = StationaryPsdTracker(bins=bins)
        self._howl_guard: ClosedLoopHowlSuppressor = ClosedLoopHowlSuppressor(bins=bins)

        self._res_depth_db: float = AecConstants.DEFAULT_RES_DEPTH_DB
        self._gain_floor_db: float = AecConstants.DEFAULT_GAIN_FLOOR_DB
        self._dereverb_enabled: bool = False
        self._dereverb_strength: float = AecConstants.DEFAULT_DEREVERB_STRENGTH
        self._room_rt60_ms: float = AecConstants.DEFAULT_RT60_MS
        self._early_reflect_ms: float = AecConstants.DEFAULT_EARLY_REFLECT_MS
        self._dereverb_reduction_db: float = AecConstants.ZERO_FLOAT

    def configure_sample_rate(self, sample_rate: int) -> bool:
        """Update sample rate used for RT60 and early-reflection frame delay math."""
        self._sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        self.reset()
        return True

    def configure_post_params(
        self,
        res_depth_db: float,
        gain_floor_db: float,
        dereverb_enabled: bool,
        dereverb_strength: float,
        room_rt60_ms: float,
        early_reflect_ms: float,
    ) -> bool:
        """Update RES and Room Dereverberation spectral parameters cleanly."""
        self._res_depth_db = float(res_depth_db)
        self._gain_floor_db = float(gain_floor_db)
        self._dereverb_enabled = bool(dereverb_enabled)
        self._dereverb_strength = float(dereverb_strength)
        self._room_rt60_ms = float(room_rt60_ms)
        self._early_reflect_ms = float(early_reflect_ms)
        return True

    def get_dereverb_reduction_db(self) -> float:
        """Return smoothed Room Dereverb late-tail attenuation in positive dB."""
        return self._dereverb_reduction_db

    def get_howl_bins_attenuated(self) -> int:
        """Return count of narrowband howling bins notched on latest hop."""
        return self._howl_guard.get_howl_bins_attenuated()

    def reset(self) -> bool:
        """Clear STFT analysis/synthesis histories, PSD smoothers, MCRA, howl & reverb estimators."""
        self._err_stft.reset()
        self._echo_stft.reset()
        self._psd_ring.fill(AecConstants.ZERO_FLOAT)
        self._ring_head = 0
        self._reverb_psd.fill(AecConstants.ZERO_FLOAT)
        self._psd_err_smooth.fill(AecConstants.ZERO_FLOAT)
        self._psd_echo_smooth.fill(AecConstants.ZERO_FLOAT)
        self._psd_transient.fill(AecConstants.ZERO_FLOAT)
        self._psd_tmp.fill(AecConstants.ZERO_FLOAT)
        self._sub_erle.fill(AecConstants.RES_SUB_ERLE_INIT)
        self._g_total.fill(AecConstants.UNITY)
        self._g_term.fill(AecConstants.UNITY)
        self._g_howl.fill(AecConstants.UNITY)
        self._gain_smooth.fill(AecConstants.UNITY)
        self._stat_tracker.reset()
        self._howl_guard.reset()
        self._dereverb_reduction_db = AecConstants.ZERO_FLOAT
        return True

    def _smooth_spectrum_3bin(self, src_psd: np.ndarray, dst_psd: np.ndarray) -> bool:
        """Apply light [0.2, 0.6, 0.2] inter-bin smoothing to prevent musical-noise tone spikes."""
        np.copyto(dst_psd, src_psd, casting="unsafe")
        if self._bins >= 3:
            side_w = AecConstants.POST_SPEC_SIDE_WEIGHT
            ctr_w = AecConstants.POST_SPEC_CENTER_WEIGHT
            dst_psd[1:-1] = side_w * src_psd[:-2] + ctr_w * src_psd[1:-1] + side_w * src_psd[2:]
        return True

    def _process_128_hop(
        self,
        err_hop: np.ndarray,
        echo_hop: np.ndarray,
        aec_active: bool,
        out_hop: np.ndarray,
        dtd_active: bool = False,
    ) -> float:
        """Run 512/128 STFT analysis, compute WebRTC subtractive RES * MCRA Dereverb * Howl guard, and OLA."""
        spec_err = self._err_stft.analyze_block(err_hop)
        psd_inst = np.real(spec_err * np.conj(spec_err)).astype(np.float32, copy=False)
        self._smooth_spectrum_3bin(psd_inst, self._psd_tmp)
        s_err = AecConstants.RES_POST_PSD_SMOOTH
        one_minus_err = AecConstants.UNITY - s_err
        self._psd_err_smooth = s_err * self._psd_err_smooth + one_minus_err * self._psd_tmp

        gain_floor = DspUnitConverter.db_to_linear(self._gain_floor_db)
        self._g_total.fill(AecConstants.UNITY)

        spec_echo = self._echo_stft.analyze_block(echo_hop)
        psd_echo_inst = np.real(spec_echo * np.conj(spec_echo)).astype(np.float32, copy=False)
        self._smooth_spectrum_3bin(psd_echo_inst, self._psd_tmp)
        self._psd_echo_smooth = s_err * self._psd_echo_smooth + one_minus_err * self._psd_tmp

        inst_erle_k = np.clip(
            (self._psd_echo_smooth + self._psd_err_smooth)
            / (self._psd_err_smooth + DspPrimitiveConstants.EPSILON),
            AecConstants.UNITY,
            AecConstants.RES_SUB_ERLE_MAX,
        )
        echo_dom = (self._psd_echo_smooth > AecConstants.RES_ECHO_DOM_MIN_PSD) & (
            self._psd_echo_smooth > AecConstants.RES_ECHO_DOM_RATIO * self._psd_err_smooth
        )
        sub_s = AecConstants.RES_SUB_ERLE_SMOOTH
        self._sub_erle = np.where(
            echo_dom,
            sub_s * self._sub_erle + (AecConstants.UNITY - sub_s) * inst_erle_k,
            self._sub_erle,
        )

        echo_energy = float(
            np.mean(np.square(echo_hop[: DspPrimitiveConstants.DEFAULT_STFT_HOP], dtype=np.float32))
        )
        if (
            aec_active
            and self._res_depth_db > AecConstants.ZERO_FLOAT
            and echo_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
        ):
            beta_res = (
                AecConstants.POST_RES_BETA_BASE
                + (self._res_depth_db / AecConstants.MAX_RES_DEPTH_DB) * AecConstants.POST_RES_BETA_SPAN
            )
            res_floor = max(gain_floor, DspUnitConverter.db_to_linear(-self._res_depth_db))
            r_hat = self._psd_echo_smooth / np.maximum(
                np.float32(AecConstants.RES_SUB_ERLE_FLOOR),
                self._sub_erle,
            )
            np.divide(
                self._psd_err_smooth - beta_res * r_hat,
                self._psd_err_smooth + DspPrimitiveConstants.EPSILON,
                out=self._g_term,
            )
            np.clip(self._g_term, res_floor, AecConstants.UNITY, out=self._g_term)
            self._g_total *= self._g_term

        self._stat_tracker.update_and_extract_transient(self._psd_err_smooth, self._psd_transient)

        if self._dereverb_enabled and self._dereverb_strength > AecConstants.ZERO_FLOAT:
            self._ring_head = (self._ring_head + 1) % AecConstants.POST_PSD_RING_FRAMES
            np.copyto(self._psd_ring[self._ring_head], self._psd_transient, casting="unsafe")

            hop_ms = (float(DspPrimitiveConstants.DEFAULT_STFT_HOP) * AecConstants.MS_PER_SEC) / float(
                self._sample_rate
            )
            d_early = max(
                1,
                min(
                    AecConstants.POST_PSD_RING_FRAMES - 1,
                    int(round(self._early_reflect_ms / hop_ms)),
                ),
            )
            delayed_idx = (self._ring_head - d_early) % AecConstants.POST_PSD_RING_FRAMES
            delayed_psd = self._psd_ring[delayed_idx]

            rt60_sec = self._room_rt60_ms / AecConstants.MS_PER_SEC
            alpha_rt60 = math.exp(
                -AecConstants.RT60_LN1000
                * float(DspPrimitiveConstants.DEFAULT_STFT_HOP)
                / (float(self._sample_rate) * rt60_sec)
            )
            self._reverb_psd = (
                alpha_rt60 * self._reverb_psd
                + (AecConstants.UNITY - alpha_rt60) * AecConstants.DEREVERB_OVER_SUB * delayed_psd
            )
            strength_scale = self._dereverb_strength / AecConstants.PERCENT_DIVISOR
            derev_floor = max(
                gain_floor,
                AecConstants.UNITY - AecConstants.DEREVERB_FLOOR_SPAN * strength_scale,
            )
            rev_ratio = self._reverb_psd / (self._psd_err_smooth + DspPrimitiveConstants.EPSILON)
            np.divide(AecConstants.UNITY, AecConstants.UNITY + strength_scale * rev_ratio, out=self._g_term)
            np.clip(self._g_term, derev_floor, AecConstants.UNITY, out=self._g_term)
            self._g_total *= self._g_term

            pre_pow = float(np.sum(self._psd_err_smooth)) + DspPrimitiveConstants.EPSILON
            post_pow = float(np.sum(self._psd_err_smooth * np.square(self._g_term))) + DspPrimitiveConstants.EPSILON
            inst_red = max(
                AecConstants.ZERO_FLOAT,
                AecConstants.DB_POWER_MULT * math.log10(pre_pow / post_pow),
            )
            t_s = AecConstants.DEREVERB_TELEM_SMOOTH
            self._dereverb_reduction_db = t_s * self._dereverb_reduction_db + (AecConstants.UNITY - t_s) * inst_red
        else:
            self._dereverb_reduction_db = AecConstants.ZERO_FLOAT

        self._howl_guard.compute_gain(
            psd_raw=psd_inst,
            has_ref=aec_active,
            dtd_active=dtd_active,
            gain_floor=gain_floor,
            out_gain=self._g_howl,
        )
        self._g_total *= self._g_howl

        np.clip(self._g_total, gain_floor, AecConstants.UNITY, out=self._g_total)
        alpha_gain = np.where(
            self._g_total < self._gain_smooth,
            np.float32(AecConstants.POST_GAIN_ATTACK),
            np.float32(AecConstants.POST_GAIN_RELEASE),
        )
        self._gain_smooth = alpha_gain * self._gain_smooth + (AecConstants.UNITY - alpha_gain) * self._g_total
        filtered_spec = spec_err * self._gain_smooth
        self._err_stft.synthesize_block(filtered_spec, out_hop)
        return self._dereverb_reduction_db

    def process_block(
        self,
        err_blk: np.ndarray,
        echo_est: np.ndarray,
        aec_active: bool,
        out_blk: np.ndarray,
        stft_required: bool | None = None,
        dtd_active: bool = False,
    ) -> float:
        """Apply single-STFT post-filter (or clean passthrough if neither RES nor Dereverb needs STFT)."""
        n = int(err_blk.shape[0])
        res_enabled = (
            (stft_required if stft_required is not None else aec_active)
            and self._res_depth_db > AecConstants.ZERO_FLOAT
        )
        if not self._dereverb_enabled and not res_enabled:
            np.copyto(out_blk[:n], err_blk[:n], casting="unsafe")
            self._dereverb_reduction_db = AecConstants.ZERO_FLOAT
            return AecConstants.ZERO_FLOAT

        hop = DspPrimitiveConstants.DEFAULT_STFT_HOP
        if n == hop:
            return self._process_128_hop(
                err_blk,
                echo_est,
                aec_active,
                out_blk,
                dtd_active=dtd_active,
            )

        offset = 0
        last_red = self._dereverb_reduction_db
        while offset + hop <= n:
            last_red = self._process_128_hop(
                err_blk[offset : offset + hop],
                echo_est[offset : offset + hop],
                aec_active,
                out_blk[offset : offset + hop],
                dtd_active=dtd_active,
            )
            offset += hop
        if offset < n:
            np.copyto(out_blk[offset:n], err_blk[offset:n], casting="unsafe")
        return last_red


class EchoCancellationNode(AudioNode, IReferenceAwareNode):
    """Combined Speaker-to-Mic AEC (WASAPI Loopback PBFDAF) and toggleable Room Dereverb node."""

    def __init__(
        self,
        node_id: str = "aec",
        name: str = "Echo Cancellation",
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )
        self._cancel_speaker_loop: bool = True
        self._ref_device: str = AecConstants.DEFAULT_REF_DEVICE
        self._aec_strength: float = AecConstants.DEFAULT_AEC_STRENGTH
        self._tail_ms: float = AecConstants.DEFAULT_TAIL_MS
        self._delay_mode: AecDelayMode = AecDelayMode.AUTO
        self._manual_delay_ms: float = AecConstants.MIN_DELAY_MS
        self._step_size: float = AecConstants.DEFAULT_STEP_SIZE
        self._dtd_sensitivity: float = AecConstants.DEFAULT_DTD_SENS
        self._res_depth_db: float = AecConstants.DEFAULT_RES_DEPTH_DB
        self._gain_floor_db: float = AecConstants.DEFAULT_GAIN_FLOOR_DB
        self._dereverb_enabled: bool = False
        self._dereverb_strength: float = AecConstants.DEFAULT_DEREVERB_STRENGTH
        self._room_rt60_ms: float = AecConstants.DEFAULT_RT60_MS
        self._early_reflect_ms: float = AecConstants.DEFAULT_EARLY_REFLECT_MS
        self._divergence_guard: bool = True

        self._delay_est: BulkDelayEstimator = BulkDelayEstimator(sample_rate=sample_rate)
        self._dtd: DoubleTalkDetector = DoubleTalkDetector(sensitivity=self._dtd_sensitivity)
        self._pbfdaf: PbfdafEchoCanceller = PbfdafEchoCanceller(
            sample_rate=sample_rate,
            tail_ms=self._tail_ms,
        )
        self._post: SpectralPostFilterService = SpectralPostFilterService(sample_rate=sample_rate)
        self._framer: AudioHopFramer = AudioHopFramer(hop_size=AecConstants.PBFDAF_BLOCK_SIZE)
        self._was_active: bool = False

        cap = AecConstants.INITIAL_SCRATCH_CAPACITY
        hop = AecConstants.PBFDAF_BLOCK_SIZE
        self._ref_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._ref_len: int = 0
        self._ref_active: bool = False
        self._mic_clean: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._ref_aligned: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._err_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._echo_est: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._hop_mic: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._hop_ref: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._hop_aligned: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._hop_err: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._hop_echo: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._hop_out: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._init_default_parameters()

    def _init_default_parameters(self) -> bool:
        """Populate default Basic + Advanced parameter dictionary cleanly."""
        self._parameters.update(
            {
                AecParamKeys.CANCEL_SPEAKER_LOOP: self._cancel_speaker_loop,
                AecParamKeys.REF_DEVICE: self._ref_device,
                AecParamKeys.AEC_STRENGTH: self._aec_strength,
                AecParamKeys.TAIL_MS: self._tail_ms,
                AecParamKeys.DELAY_MODE: self._delay_mode.value,
                AecParamKeys.MANUAL_DELAY_MS: self._manual_delay_ms,
                AecParamKeys.STEP_SIZE: self._step_size,
                AecParamKeys.DTD_SENSITIVITY: self._dtd_sensitivity,
                AecParamKeys.RES_DEPTH_DB: self._res_depth_db,
                AecParamKeys.GAIN_FLOOR_DB: self._gain_floor_db,
                AecParamKeys.DEREVERB_ENABLED: self._dereverb_enabled,
                AecParamKeys.DEREVERB_STRENGTH: self._dereverb_strength,
                AecParamKeys.ROOM_RT60_MS: self._room_rt60_ms,
                AecParamKeys.EARLY_REFLECT_MS: self._early_reflect_ms,
                AecParamKeys.DIVERGENCE_GUARD: self._divergence_guard,
            }
        )
        self._sync_post_filter()
        return True

    def _sync_post_filter(self) -> bool:
        """Push post-filter config down cleanly."""
        return self._post.configure_post_params(
            res_depth_db=self._res_depth_db,
            gain_floor_db=self._gain_floor_db,
            dereverb_enabled=self._dereverb_enabled,
            dereverb_strength=self._dereverb_strength,
            room_rt60_ms=self._room_rt60_ms,
            early_reflect_ms=self._early_reflect_ms,
        )

    def _ensure_scratch_capacity(self, n: int) -> bool:
        """Grow pre-allocated arrays only if block size exceeds initial capacity."""
        if self._out_buf.shape[0] < n:
            self._ref_buf = np.zeros(n, dtype=np.float32)
            self._mic_clean = np.zeros(n, dtype=np.float32)
            self._ref_aligned = np.zeros(n, dtype=np.float32)
            self._err_buf = np.zeros(n, dtype=np.float32)
            self._echo_est = np.zeros(n, dtype=np.float32)
            self._out_buf = np.zeros(n, dtype=np.float32)
        return True

    def set_reference_buffer(self, ref_buffer: np.ndarray, has_signal: bool) -> bool:
        """Bind single-popped speaker loopback buffer without allocating on RT path."""
        n = int(ref_buffer.shape[0])
        self._ensure_scratch_capacity(n)
        DspUnitConverter.sanitize_into(ref_buffer, self._ref_buf)
        self._ref_len = n
        self._ref_active = bool(has_signal)
        return True

    def has_reference_signal(self) -> bool:
        """Return True when active speaker loopback audio was supplied for current block."""
        return self._ref_active

    def set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Propagate sample rate updates to GCC-PHAT delay estimator, PBFDAF, and STFT post-filter."""
        res = super().set_sample_rate(sample_rate)
        if res.is_ok():
            self._delay_est.configure(self._sample_rate)
            self._pbfdaf.configure(self._sample_rate, self._tail_ms)
            self._post.configure_sample_rate(self._sample_rate)
        return res

    def clear_parameters(self) -> bool:
        """Reset all AEC fields and adaptive buffers before re-hydration or rollback."""
        res = super().clear_parameters()
        self._cancel_speaker_loop = True
        self._ref_device = AecConstants.DEFAULT_REF_DEVICE
        self._aec_strength = AecConstants.DEFAULT_AEC_STRENGTH
        self._tail_ms = AecConstants.DEFAULT_TAIL_MS
        self._delay_mode = AecDelayMode.AUTO
        self._manual_delay_ms = AecConstants.MIN_DELAY_MS
        self._step_size = AecConstants.DEFAULT_STEP_SIZE
        self._dtd_sensitivity = AecConstants.DEFAULT_DTD_SENS
        self._res_depth_db = AecConstants.DEFAULT_RES_DEPTH_DB
        self._gain_floor_db = AecConstants.DEFAULT_GAIN_FLOOR_DB
        self._dereverb_enabled = False
        self._dereverb_strength = AecConstants.DEFAULT_DEREVERB_STRENGTH
        self._room_rt60_ms = AecConstants.DEFAULT_RT60_MS
        self._early_reflect_ms = AecConstants.DEFAULT_EARLY_REFLECT_MS
        self._divergence_guard = True
        self._dtd.set_sensitivity(self._dtd_sensitivity)
        self._pbfdaf.configure(self._sample_rate, self._tail_ms)
        self._sync_post_filter()
        return res

    def is_aec_effective(self) -> bool:
        """Return True when speaker cancellation is enabled and Basic strength > 0%."""
        if not self._cancel_speaker_loop:
            return False
        if self._config_mode == NodeConfigMode.BASIC and self._aec_strength <= AecConstants.ZERO_FLOAT:
            return False
        return True

    def is_dereverb_effective(self) -> bool:
        """Return True when Room Dereverb is enabled with non-zero strength."""
        return self._dereverb_enabled and self._dereverb_strength > AecConstants.ZERO_FLOAT

    def is_loopback_required(self) -> bool:
        """Return True when WASAPI loopback capture should be kept open for this node."""
        return self.is_enabled() and self.is_aec_effective()

    def apply_basic_macros(self) -> bool:
        """Derive effective stepSize, resDepthDb, and dtdSensitivity cleanly from Basic Mode strength."""
        if self._config_mode != NodeConfigMode.BASIC:
            return False
        if self._aec_strength <= AecConstants.ZERO_FLOAT:
            self._step_size = AecConstants.ZERO_FLOAT
            self._res_depth_db = AecConstants.ZERO_FLOAT
            self._parameters[AecParamKeys.STEP_SIZE] = AecConstants.BASIC_MIN_STEP_SIZE
            self._parameters[AecParamKeys.RES_DEPTH_DB] = AecConstants.ZERO_FLOAT
        else:
            frac = self._aec_strength / AecConstants.PERCENT_DIVISOR
            self._step_size = round(AecConstants.BASIC_MIN_STEP_SIZE + AecConstants.BASIC_SPAN_STEP_SIZE * frac, 4)
            self._res_depth_db = round(AecConstants.BASIC_MAX_RES_DEPTH_DB * frac, 2)
            self._dtd_sensitivity = round(AecConstants.BASIC_MIN_DTD_SENS + AecConstants.BASIC_SPAN_DTD_SENS * frac, 4)
            self._parameters[AecParamKeys.STEP_SIZE] = self._step_size
            self._parameters[AecParamKeys.RES_DEPTH_DB] = self._res_depth_db
            self._parameters[AecParamKeys.DTD_SENSITIVITY] = self._dtd_sensitivity
        self._dtd.set_sensitivity(self._dtd_sensitivity)
        self._sync_post_filter()
        return True

    def set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Set configuration mode and enforce Basic macro derivations when entering BASIC."""
        res = super().set_config_mode(mode)
        if mode == NodeConfigMode.BASIC:
            self.apply_basic_macros()
        return res

    def apply_parameter_batch(
        self,
        params: dict[str, object],
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
    ) -> ServiceResult[bool]:
        """Atomically apply batch updates, letting Basic Mode aecStrength override stale Advanced keys."""
        res = super().apply_parameter_batch(params, enabled=enabled, mode=mode)
        if res.is_ok() and self._config_mode == NodeConfigMode.BASIC:
            self.apply_basic_macros()
        return res

    def reset(self) -> bool:
        """Reset delay lock, adaptive filter weights, DTD hold, framer FIFOs, and STFT post-filter."""
        self._delay_est.reset()
        self._dtd.reset()
        self._pbfdaf.reset()
        self._post.reset()
        self._framer.reset()
        self._hop_echo.fill(AecConstants.ZERO_FLOAT)
        self._echo_est.fill(AecConstants.ZERO_FLOAT)
        self._ref_len = 0
        self._ref_active = False
        self._was_active = False
        return True

    def set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply all Basic macro and Advanced AEC/Dereverb parameters."""
        if param_name == AecParamKeys.CANCEL_SPEAKER_LOOP:
            parsed = DspValueValidator.parse_bool(value, AecConstants.MSG_INVALID_BOOL)
            flag = parsed.get_data()
            if parsed.is_err() or flag is None:
                return ServiceResult.err(parsed.get_message(), code=parsed.get_code(), data=False)
            self._cancel_speaker_loop = flag
            return super().set_parameter(param_name, flag)

        if param_name == AecParamKeys.REF_DEVICE:
            if not isinstance(value, str):
                return ServiceResult.err(
                    AecConstants.MSG_INVALID_REF_DEVICE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self._ref_device = value.strip() or AecConstants.DEFAULT_REF_DEVICE
            return super().set_parameter(param_name, self._ref_device)

        if param_name == AecParamKeys.AEC_STRENGTH:
            parsed_s = DspValueValidator.parse_finite_float(
                value,
                AecConstants.MIN_AEC_STRENGTH,
                AecConstants.MAX_AEC_STRENGTH,
                AecConstants.MSG_INVALID_STRENGTH,
            )
            pct = parsed_s.get_data()
            if parsed_s.is_err() or pct is None:
                return ServiceResult.err(parsed_s.get_message(), code=parsed_s.get_code(), data=False)
            self._aec_strength = pct
            if self._config_mode == NodeConfigMode.BASIC:
                self.apply_basic_macros()
            return super().set_parameter(param_name, pct)

        if param_name == AecParamKeys.TAIL_MS:
            parsed_t = DspValueValidator.parse_finite_float(
                value,
                AecConstants.MIN_TAIL_MS,
                AecConstants.MAX_TAIL_MS,
                AecConstants.MSG_INVALID_TAIL,
            )
            tail = parsed_t.get_data()
            if parsed_t.is_err() or tail is None:
                return ServiceResult.err(parsed_t.get_message(), code=parsed_t.get_code(), data=False)
            self._tail_ms = tail
            self._pbfdaf.configure(self._sample_rate, tail)
            return super().set_parameter(param_name, tail)

        if param_name == AecParamKeys.DELAY_MODE:
            parsed_m = DspValueValidator.parse_str_choice(
                value,
                (AecDelayMode.AUTO.value, AecDelayMode.MANUAL.value),
                AecConstants.MSG_INVALID_DELAY_MODE,
            )
            mode_str = parsed_m.get_data()
            if parsed_m.is_err() or mode_str is None:
                return ServiceResult.err(parsed_m.get_message(), code=parsed_m.get_code(), data=False)
            self._delay_mode = AecDelayMode(mode_str)
            return super().set_parameter(param_name, mode_str)

        if param_name == AecParamKeys.MANUAL_DELAY_MS:
            parsed_d = DspValueValidator.parse_finite_float(
                value,
                AecConstants.MIN_DELAY_MS,
                AecConstants.MAX_DELAY_MS,
                AecConstants.MSG_INVALID_DELAY_MS,
            )
            d_ms = parsed_d.get_data()
            if parsed_d.is_err() or d_ms is None:
                return ServiceResult.err(parsed_d.get_message(), code=parsed_d.get_code(), data=False)
            self._manual_delay_ms = d_ms
            return super().set_parameter(param_name, d_ms)

        if param_name == AecParamKeys.STEP_SIZE:
            parsed_mu = DspValueValidator.parse_finite_float(
                value,
                AecConstants.MIN_STEP_SIZE,
                AecConstants.MAX_STEP_SIZE,
                AecConstants.MSG_INVALID_STEP,
            )
            mu = parsed_mu.get_data()
            if parsed_mu.is_err() or mu is None:
                return ServiceResult.err(parsed_mu.get_message(), code=parsed_mu.get_code(), data=False)
            self._step_size = mu
            return super().set_parameter(param_name, mu)

        if param_name == AecParamKeys.DTD_SENSITIVITY:
            parsed_dtd = DspValueValidator.parse_finite_float(
                value,
                AecConstants.MIN_DTD_SENS,
                AecConstants.MAX_DTD_SENS,
                AecConstants.MSG_INVALID_DTD,
            )
            sens = parsed_dtd.get_data()
            if parsed_dtd.is_err() or sens is None:
                return ServiceResult.err(parsed_dtd.get_message(), code=parsed_dtd.get_code(), data=False)
            self._dtd_sensitivity = sens
            self._dtd.set_sensitivity(sens)
            return super().set_parameter(param_name, sens)

        if param_name == AecParamKeys.RES_DEPTH_DB:
            parsed_res = DspValueValidator.parse_finite_float(
                value,
                AecConstants.MIN_RES_DEPTH_DB,
                AecConstants.MAX_RES_DEPTH_DB,
                AecConstants.MSG_INVALID_RES,
            )
            depth = parsed_res.get_data()
            if parsed_res.is_err() or depth is None:
                return ServiceResult.err(parsed_res.get_message(), code=parsed_res.get_code(), data=False)
            self._res_depth_db = depth
            self._sync_post_filter()
            return super().set_parameter(param_name, depth)

        if param_name == AecParamKeys.GAIN_FLOOR_DB:
            parsed_fl = DspValueValidator.parse_finite_float(
                value,
                AecConstants.MIN_GAIN_FLOOR_DB,
                AecConstants.MAX_GAIN_FLOOR_DB,
                AecConstants.MSG_INVALID_FLOOR,
            )
            fl = parsed_fl.get_data()
            if parsed_fl.is_err() or fl is None:
                return ServiceResult.err(parsed_fl.get_message(), code=parsed_fl.get_code(), data=False)
            self._gain_floor_db = fl
            self._sync_post_filter()
            return super().set_parameter(param_name, fl)

        if param_name == AecParamKeys.DEREVERB_ENABLED:
            parsed_de = DspValueValidator.parse_bool(value, AecConstants.MSG_INVALID_BOOL)
            de = parsed_de.get_data()
            if parsed_de.is_err() or de is None:
                return ServiceResult.err(parsed_de.get_message(), code=parsed_de.get_code(), data=False)
            self._dereverb_enabled = de
            self._sync_post_filter()
            return super().set_parameter(param_name, de)

        if param_name == AecParamKeys.DEREVERB_STRENGTH:
            parsed_ds = DspValueValidator.parse_finite_float(
                value,
                AecConstants.MIN_DEREVERB_STRENGTH,
                AecConstants.MAX_DEREVERB_STRENGTH,
                AecConstants.MSG_INVALID_STRENGTH,
            )
            ds = parsed_ds.get_data()
            if parsed_ds.is_err() or ds is None:
                return ServiceResult.err(parsed_ds.get_message(), code=parsed_ds.get_code(), data=False)
            self._dereverb_strength = ds
            self._sync_post_filter()
            return super().set_parameter(param_name, ds)

        if param_name == AecParamKeys.ROOM_RT60_MS:
            parsed_rt = DspValueValidator.parse_finite_float(
                value,
                AecConstants.MIN_RT60_MS,
                AecConstants.MAX_RT60_MS,
                AecConstants.MSG_INVALID_RT60,
            )
            rt = parsed_rt.get_data()
            if parsed_rt.is_err() or rt is None:
                return ServiceResult.err(parsed_rt.get_message(), code=parsed_rt.get_code(), data=False)
            self._room_rt60_ms = rt
            self._sync_post_filter()
            return super().set_parameter(param_name, rt)

        if param_name == AecParamKeys.EARLY_REFLECT_MS:
            parsed_er = DspValueValidator.parse_finite_float(
                value,
                AecConstants.MIN_EARLY_REFLECT_MS,
                AecConstants.MAX_EARLY_REFLECT_MS,
                AecConstants.MSG_INVALID_EARLY,
            )
            er = parsed_er.get_data()
            if parsed_er.is_err() or er is None:
                return ServiceResult.err(parsed_er.get_message(), code=parsed_er.get_code(), data=False)
            self._early_reflect_ms = er
            self._sync_post_filter()
            return super().set_parameter(param_name, er)

        if param_name == AecParamKeys.DIVERGENCE_GUARD:
            parsed_dg = DspValueValidator.parse_bool(value, AecConstants.MSG_INVALID_BOOL)
            dg = parsed_dg.get_data()
            if parsed_dg.is_err() or dg is None:
                return ServiceResult.err(parsed_dg.get_message(), code=parsed_dg.get_code(), data=False)
            self._divergence_guard = dg
            return super().set_parameter(param_name, dg)

        return super().set_parameter(param_name, value)

    def create_audition_clone(self) -> AudioNode:
        """Create an isolated shadow copy preserving parameters with independent filter memory."""
        clone = EchoCancellationNode(
            node_id=self._node_id,
            name=self._name,
            sample_rate=self._sample_rate,
            implementation_status=self._implementation_status,
        )
        clone.sync_from(self)
        return clone

    def _publish_telemetry(self, ref_slice: np.ndarray, erle_db: float, derev_db: float) -> bool:
        """Update real-time diagnostic metrics for browser popup telemetry card."""
        ref_rms = float(np.sqrt(np.mean(np.square(ref_slice, dtype=np.float32))))
        ref_dbfs = DspUnitConverter.linear_to_db(ref_rms)
        self._telemetry.set_custom_metric(AecTelemetryKeys.LOOPBACK_DBFS, round(ref_dbfs, 1))
        self._telemetry.set_custom_metric(AecTelemetryKeys.LOOPBACK_ACTIVE, self._ref_active)
        self._telemetry.set_custom_metric(
            AecTelemetryKeys.ESTIMATED_DELAY_MS,
            round(self._delay_est.get_estimated_delay_ms(), 1),
        )
        self._telemetry.set_custom_metric(
            AecTelemetryKeys.DELAY_LOCKED,
            self._delay_est.is_locked(),
        )
        self._telemetry.set_custom_metric(AecTelemetryKeys.ERLE_DB, round(erle_db, 1))
        self._telemetry.set_custom_metric(AecTelemetryKeys.DTD_ACTIVE, self._dtd.is_double_talk())
        self._telemetry.set_custom_metric(
            AecTelemetryKeys.DEREVERB_REDUCTION_DB,
            round(derev_db, 1),
        )
        self._telemetry.set_custom_metric(
            AecTelemetryKeys.DIVERGENCE_RESETS,
            float(self._pbfdaf.get_divergence_resets()),
        )
        aec_state = AecOperatingState.from_runtime_flags(
            has_ref=(self.is_aec_effective() and self._ref_active),
            locked=self._delay_est.is_locked(),
            dtd=self._dtd.is_double_talk(),
        )
        self._telemetry.set_custom_metric(AecTelemetryKeys.AEC_STATE, aec_state.value)
        self._telemetry.set_custom_metric(
            AecTelemetryKeys.HOWL_BINS_SUPPRESSED,
            self._post.get_howl_bins_attenuated(),
        )
        return True

    def _run_128_hop_pipeline(
        self,
        mic_128: np.ndarray,
        ref_128: np.ndarray,
        aligned_128: np.ndarray,
        err_128: np.ndarray,
        echo_128: np.ndarray,
        out_128: np.ndarray,
        aec_on: bool,
    ) -> tuple[float, float]:
        """Run one aligned 128-sample hop through GCC-PHAT, DTD, Dual-Filter PBFDAF, and Wiener post-filter."""
        erle_db = AecConstants.ZERO_FLOAT
        if aec_on:
            self._delay_est.push_and_align(
                ref_in=ref_128,
                mic_in=mic_128,
                aligned_out=aligned_128,
                manual_ms=self._manual_delay_ms,
                auto_mode=(self._delay_mode == AecDelayMode.AUTO),
                current_erle_db=self._pbfdaf.get_erle_db(),
                tail_samples=self._pbfdaf.get_partitions() * AecConstants.PBFDAF_BLOCK_SIZE,
                dtd_active=self._dtd.is_double_talk(),
            )
            if self._delay_est.consume_delay_jump():
                self._pbfdaf.reset()
                self._dtd.reset()
                echo_128.fill(AecConstants.ZERO_FLOAT)
            erle_db = self._pbfdaf.process_block(
                mic_blk=mic_128,
                aligned_ref=aligned_128,
                step_size=self._step_size,
                alpha_dtd=AecConstants.DTD_MAX_ALPHA,
                divergence_guard=self._divergence_guard,
                err_out=err_128,
                echo_out=echo_128,
                dtd=self._dtd,
                has_ref=self._ref_active,
            )
        else:
            np.copyto(err_128, mic_128, casting="unsafe")
            echo_128.fill(AecConstants.ZERO_FLOAT)

        derev_db = self._post.process_block(
            err_blk=err_128,
            echo_est=echo_128,
            aec_active=(aec_on and self._ref_active),
            out_blk=out_128,
            stft_required=aec_on,
            dtd_active=self._dtd.is_double_talk(),
        )
        return (erle_db, derev_db)

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Execute delay alignment + Dual-Filter PBFDAF + shared-STFT RES/Dereverb for any block size."""
        n = int(audio_buffer.shape[0])
        if n <= 0:
            return audio_buffer
        aec_on = self.is_aec_effective()
        derev_on = self.is_dereverb_effective()
        if not aec_on and not derev_on:
            if self._was_active:
                self.reset()
            self._telemetry.set_custom_metric(AecTelemetryKeys.LOOPBACK_DBFS, DspBaseConstants.SILENCE_DBFS)
            self._telemetry.set_custom_metric(AecTelemetryKeys.LOOPBACK_ACTIVE, False)
            self._telemetry.set_custom_metric(AecTelemetryKeys.ERLE_DB, AecConstants.ZERO_FLOAT)
            self._telemetry.set_custom_metric(AecTelemetryKeys.DTD_ACTIVE, False)
            self._telemetry.set_custom_metric(
                AecTelemetryKeys.DEREVERB_REDUCTION_DB,
                AecConstants.ZERO_FLOAT,
            )
            self._telemetry.set_custom_metric(
                AecTelemetryKeys.AEC_STATE,
                AecOperatingState.IDLE_NO_REF.value,
            )
            self._telemetry.set_custom_metric(AecTelemetryKeys.HOWL_BINS_SUPPRESSED, 0)
            return audio_buffer

        if not self._was_active:
            self._framer.reset()
            self._post.reset()
            self._hop_echo.fill(AecConstants.ZERO_FLOAT)
            self._echo_est.fill(AecConstants.ZERO_FLOAT)
            self._was_active = True

        self._ensure_scratch_capacity(n)
        DspUnitConverter.sanitize_into(audio_buffer, self._mic_clean)
        if self._ref_len < n:
            self._ref_buf[:n].fill(AecConstants.ZERO_FLOAT)
        ref_slice = self._ref_buf[:n]

        hop = AecConstants.PBFDAF_BLOCK_SIZE
        if n == hop and self._framer.is_clean_aligned():
            erle_db, derev_db = self._run_128_hop_pipeline(
                mic_128=self._mic_clean[:hop],
                ref_128=ref_slice[:hop],
                aligned_128=self._ref_aligned[:hop],
                err_128=self._err_buf[:hop],
                echo_128=self._echo_est[:hop],
                out_128=self._out_buf[:hop],
                aec_on=aec_on,
            )
            self._publish_telemetry(ref_slice, erle_db, derev_db)
            return self._out_buf[:hop]

        # Arbitrary block sizes (64, 139, 140, 256, etc.) framed seamlessly in constant-latency 128-spl hops
        self._framer.push_pair(self._mic_clean, ref_slice, n)
        erle_db = self._pbfdaf.get_erle_db() if aec_on else AecConstants.ZERO_FLOAT
        derev_db = self._post.get_dereverb_reduction_db() if derev_on else AecConstants.ZERO_FLOAT
        while self._framer.has_hop():
            self._framer.pop_hop_pair(self._hop_mic, self._hop_ref)
            erle_db, derev_db = self._run_128_hop_pipeline(
                mic_128=self._hop_mic,
                ref_128=self._hop_ref,
                aligned_128=self._hop_aligned,
                err_128=self._hop_err,
                echo_128=self._hop_echo,
                out_128=self._hop_out,
                aec_on=aec_on,
            )
            self._framer.push_output_hop(self._hop_out)

        self._framer.pop_output(self._out_buf, n)
        self._publish_telemetry(ref_slice, erle_db, derev_db)
        return self._out_buf[:n]


__all__ = [
    "AecDelayMode",
    "AecOperatingState",
    "AecConstants",
    "AecParamKeys",
    "AecTelemetryKeys",
    "AecPresetCatalog",
    "BulkDelayEstimator",
    "DoubleTalkDetector",
    "PbfdafEchoCanceller",
    "StationaryPsdTracker",
    "ClosedLoopHowlSuppressor",
    "SpectralPostFilterService",
    "EchoCancellationNode",
]
