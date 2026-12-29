"""Bounds, filter geometry, thresholds, and messages for EchoCancellationNode."""

from src.dsp_core import DspBaseConstants, TimeUnitConstants
from src.dsp_math import DspPrimitiveConstants
from src.dsp_nodes.aec.enums import AecDelayMode


class AecConstants:
    """Bounds, filter geometry, thresholds, and messages for EchoCancellationNode."""

    # Node title, decimals of published values and factory switch positions.
    DEFAULT_NAME: str = "Echo Cancelling"
    METRIC_DECIMALS: int = 1
    GAIN_DECIMALS: int = 2
    MACRO_DECIMALS: int = 4
    DEFAULT_CANCEL_SPEAKER_LOOP: bool = True
    DEFAULT_DELAY_MODE: AecDelayMode = AecDelayMode.AUTO
    DEFAULT_DEREVERB_ENABLED: bool = False
    DEFAULT_DIVERGENCE_GUARD: bool = True
    # Adaptive filter geometry (acoustic_echo_cancellation.md 2.1): one hop, FFT and spectrum.
    PBFDAF_BLOCK_SIZE: int = DspPrimitiveConstants.DEFAULT_STFT_HOP  # hops feed the post filter
    PBFDAF_FFT_SIZE: int = 2 * PBFDAF_BLOCK_SIZE  # 50 % overlap-save
    PBFDAF_BINS: int = PBFDAF_FFT_SIZE // 2 + 1
    # Larger blocks go through the hop queue in steps; the queue holds one step plus one hop.
    HOP_QUEUE_STEP_SAMPLES: int = 1024
    HOP_QUEUE_CAPACITY: int = 2048
    # STFT overlap (up to one frame) plus one hop of the FIFO: output is complete after this.
    RESUME_WARMUP_SAMPLES: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE + PBFDAF_BLOCK_SIZE
    # Fade-in of the speaker sound after a pause: longer starts softer but cancels later.
    REFERENCE_FADE_MS: float = 6.0
    # Room tail the filter covers, and the delay range. A longer tail cancels later
    # reflections, costs more CPU and learns more slowly.
    MIN_PARTITIONS: int = 12
    MAX_PARTITIONS: int = 96
    MAX_DELAY_MS: float = 250.0
    MIN_DELAY_MS: float = 0.0
    DEFAULT_TAIL_MS: float = 128.0
    MIN_TAIL_MS: float = 32.0
    MAX_TAIL_MS: float = 256.0
    # What the Basic strength slider sets: value at 0 %, plus the span up to 100 %. The step
    # size stays at its lowest value up to about 5 %.
    BASIC_MIN_STEP_SIZE: float = 0.165
    BASIC_SPAN_STEP_SIZE: float = 0.7425
    STEP_SIZE_DECIMALS: int = 6
    BASIC_MAX_RES_DEPTH_DB: float = 22.0
    BASIC_MIN_DTD_SENS: float = 0.45
    BASIC_SPAN_DTD_SENS: float = 0.30
    PERCENT_DIVISOR: float = 100.0  # unit of the strength settings
    MIN_AEC_STRENGTH: float = 0.0
    MAX_AEC_STRENGTH: float = 100.0
    DEFAULT_AEC_STRENGTH: float = 75.0
    DEFAULT_SHARE: float = DEFAULT_AEC_STRENGTH / PERCENT_DIVISOR
    # User settings, their ranges and defaults (same document, sections 2.2, 2.3 and 3). A new
    # node is in Basic mode, so what the strength sets starts at what the default strength gives.
    # The step size is the highest learning rate itself. Larger: it learns faster but less
    # stably, the sensitivity sees double talk sooner, the depth and the strengths cut more,
    # a higher gain floor cuts less, a longer RT60 expects more reverberation.
    MIN_STEP_SIZE: float = 0.20
    MAX_STEP_SIZE: float = 0.85
    DEFAULT_STEP_SIZE: float = round(
        BASIC_MIN_STEP_SIZE + BASIC_SPAN_STEP_SIZE * DEFAULT_SHARE, STEP_SIZE_DECIMALS
    )
    MIN_DTD_SENS: float = 0.10
    MAX_DTD_SENS: float = 0.90
    DEFAULT_DTD_SENS: float = round(
        BASIC_MIN_DTD_SENS + BASIC_SPAN_DTD_SENS * DEFAULT_SHARE, MACRO_DECIMALS
    )
    MIN_RES_DEPTH_DB: float = 0.0
    MAX_RES_DEPTH_DB: float = 36.0
    DEFAULT_RES_DEPTH_DB: float = round(BASIC_MAX_RES_DEPTH_DB * DEFAULT_SHARE, GAIN_DECIMALS)
    MIN_GAIN_FLOOR_DB: float = -60.0
    MAX_GAIN_FLOOR_DB: float = -6.0
    DEFAULT_GAIN_FLOOR_DB: float = -24.0
    MIN_DEREVERB_STRENGTH: float = 0.0
    MAX_DEREVERB_STRENGTH: float = 100.0
    DEFAULT_DEREVERB_STRENGTH: float = 45.0
    MIN_RT60_MS: float = 150.0
    MAX_RT60_MS: float = 1200.0
    DEFAULT_RT60_MS: float = 450.0
    MIN_EARLY_REFLECT_MS: float = 20.0
    MAX_EARLY_REFLECT_MS: float = 60.0
    DEFAULT_EARLY_REFLECT_MS: float = 32.0
    DEFAULT_REF_DEVICE: str = DspBaseConstants.DEFAULT_SPEAKER_ID

    # GCC-PHAT delay search (same document, 2.6). Higher peak ratios and longer streaks give
    # fewer false locks but slower ones; a longer update interval saves CPU; the pre margin
    # keeps room before the direct echo.
    CORR_WINDOW_SAMPLES: int = 16384
    CORR_FFT_SIZE: int = 2 * CORR_WINDOW_SAMPLES  # zero padded: no circular wrap
    CORR_UPDATE_INTERVAL_BLOCKS: int = 16
    CORR_PRE_MARGIN_SAMPLES: int = 128
    CORR_MIN_PSR: float = 4.5
    CORR_RELOCK_MIN_PSR: float = 5.5
    CORR_INIT_STREAK: int = 2
    CORR_RELOCK_STREAK: int = 3
    CORR_STREAK_MAX_MISSED: int = 8  # evaluations without a usable peak; 0.34 s at 48 kHz
    CORR_LOCK_TOLERANCE_SAMPLES: int = 24
    CORR_NEIGHBORHOOD_SAMPLES: int = 32
    CORR_MIN_REF_ENERGY: float = 1e-6
    ZERO_DELAY_FAST_ZONE_SAMPLES: int = 512
    # Watch over the locked delay (aec_delay_estimation.md 3.2 and 4). Longer times and
    # higher counts probe and unlock later; a higher low-ERLE limit does so sooner.
    DELAY_RESET_BYPASS_ERLE_DB: float = 5.0
    DELAY_TAIL_GUARD_MARGIN: int = 512
    DELAY_UNLOCK_LOW_ERLE_DB: float = 2.5
    DELAY_DTD_PROBE_MS: float = 300.0
    DELAY_PROBE_DIV_RESETS: int = 1
    DELAY_UNLOCK_POOR_ERLE_MS: float = 850.0
    DELAY_UNLOCK_DIV_RESETS: int = 2
    DELAY_HEALTHY_CONFIRM_MS: float = 85.0
    DELAY_HEALTHY_DECAY_STEP: int = 4
    DELAY_UNLOCK_COOLDOWN_MS: float = 512.0
    DELAY_DEGRADED_HEADROOM_FRAC: float = 0.50

    # Step size of the adaptive filter after Valin (acoustic_echo_cancellation.md 2.5).
    # Smoothing factors near 1 react slowly; more regularisation or leak adapts more
    # cautiously; the cold gains speed up an untrained filter.
    SXX_DECAY: float = 0.78
    NLMS_REG_DELTA: float = 1e-5
    NLMS_REG_FRACTION: float = 0.01
    NLMS_LEAK: float = 1e-4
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
    VALIN_SEE_EPS: float = 1e-6
    VALIN_YY_MIN_SUM: float = 1e-5
    # Echo loss meter and the two-filter guards (same document, 2.1). Higher divergence
    # ratios and patience reset later; higher promote ratios copy the shadow filter sooner.
    ERLE_SMOOTH_DECAY: float = 0.85
    MAX_ERLE_DB: float = 45.0
    DIVERGENCE_RATIO: float = 1.85
    DIVERGENCE_PATIENCE_BLOCKS: int = 4
    SHADOW_PROMOTE_RATIO: float = 0.95
    SHADOW_PROMOTE_MIC_RATIO: float = 0.96
    SHADOW_PROMOTE_STREAK: int = 2
    FG_DIV_RATIO: float = 1.25
    FG_DIV_DECAY: float = 0.25
    # Sizes at the default rate, then the energies below which a guard does not judge.
    DEFAULT_PARTITIONS: int = (
        int(DEFAULT_TAIL_MS) * DspBaseConstants.DEFAULT_SAMPLE_RATE
        // (TimeUnitConstants.MS_PER_SEC * PBFDAF_BLOCK_SIZE)
    )
    DEFAULT_MAX_DELAY_SAMPLES: int = (
        int(MAX_DELAY_MS) * DspBaseConstants.DEFAULT_SAMPLE_RATE // TimeUnitConstants.MS_PER_SEC
    )
    GCC_PHAT_MAG_FLOOR_FRAC: float = 1e-4
    ENERGY_ACTIVE_FLOOR: float = 1e-8
    DIV_MIC_FLOOR: float = 1e-5
    DIV_ENERGY_EPS: float = 1e-6
    PROMOTE_ENERGY_EPS: float = 1e-9
    ERLE_IDLE_DECAY: float = 0.98

    # Double-talk detector (same document, 2.5). A larger Geigel cap, cold-start cap or
    # excess base detects less; higher correlation limits call less of the signal echo.
    DTD_TAIL_BLOCKS: int = 96
    DTD_HOLD_BLOCKS: int = 10
    DTD_MIN_REF_ENERGY: float = 1e-7
    DTD_MIN_MIC_ENERGY: float = 1e-5
    DTD_MIN_ECHO_ENERGY: float = 1e-6
    DTD_ENERGY_SMOOTH: float = 0.85
    DTD_CORR_SMOOTH: float = 0.75
    DTD_GEIGEL_BASE: float = 2.6
    DTD_GEIGEL_SLOPE: float = 1.2
    DTD_COLD_START_GAIN_CAP: float = 16.0
    DTD_MAX_PATH_GAIN: float = 25.0
    DTD_PATH_GAIN_UP_SMOOTH: float = 0.55
    DTD_PATH_GAIN_DOWN_SMOOTH: float = 0.94
    DTD_CORR_BASE: float = 0.25
    DTD_CORR_SLOPE: float = 0.40
    DTD_EXCESS_BASE: float = 2.2

    POST_BINS: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE // 2 + 1  # post filter spectra
    # The STFT delays the sound by its overlap; a cleared one is filled after as many samples.
    POST_OVERLAP_SAMPLES: int = (
        DspPrimitiveConstants.DEFAULT_STFT_SIZE - DspPrimitiveConstants.DEFAULT_STFT_HOP
    )
    # Residual echo suppression in the STFT (same document, 2.2 and 2.6). Gain and spectrum
    # smoothing near 1 react slowly; a larger beta or path gain removes more.
    POST_PSD_RING_FRAMES: int = 32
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
    # Fallback from the speaker signal while the linear filter has no estimate
    # (aec_howl_and_res_fallback.md 2.2 and 4). More hops engage later or hold longer.
    RES_FALLBACK_HOLD_DECAY: float = 0.88
    RES_FALLBACK_PATH_GAIN: float = 0.50
    RES_FALLBACK_COLD_HOPS: int = 6
    RES_FALLBACK_POST_RESET_HOPS: int = 48
    RES_FALLBACK_LOW_ERLE_HOPS: int = 32
    RES_FALLBACK_MIN_ERLE_DB: float = 3.0
    RES_FALLBACK_DTD_GAIN_FLOOR_DB: float = -12.0
    POST_RES_BETA_BASE: float = 0.75
    POST_RES_BETA_SPAN: float = 1.15
    # Late reverberation removal (acoustic_echo_cancellation.md 2.3): a larger subtraction or
    # floor span removes more.
    DEREVERB_OVER_SUB: float = 0.65
    DEREVERB_FLOOR_SPAN: float = 0.75
    DEREVERB_TELEM_SMOOTH: float = 0.85

    # Stationary noise tracker under the dereverb (same section). A higher delta or alpha_p
    # changes how soon a bin counts as signal; a larger gamma leaves less to dereverberate.
    MCRA_SUBWIN_HOPS: int = 100
    MCRA_DELTA: float = 5.0
    MCRA_ALPHA_P: float = 0.20
    MCRA_ALPHA_D: float = 0.85
    MCRA_EXCESS_GAMMA: float = 3.0

    # Howl notch (same document, 2.4). Higher ratios, powers and streaks notch less and later.
    HOWL_PNPR_LINEAR: float = 16.0
    HOWL_PAPR_LINEAR: float = 16.0
    HOWL_STREAK_HOPS: int = 6
    HOWL_MIN_BIN_POWER: float = 1e-6
    HOWL_OUTER_RADIUS: int = 5
    HOWL_INNER_RADIUS: int = 1
    # Emergency notch that works during double talk (aec_howl_and_res_fallback.md 2.1 and 4):
    # stricter than the normal one; a higher harmonic ratio limit protects more speech.
    HOWL_EMERGENCY_PNPR_LINEAR: float = 64.0
    HOWL_EMERGENCY_PAPR_LINEAR: float = 32.0
    HOWL_EMERGENCY_PHPR_LINEAR: float = 10.0
    HOWL_EMERGENCY_CLIP_OVERRIDE_POWER: float = 0.25
    HOWL_EMERGENCY_IMS_RATIO: float = 0.70
    HOWL_EMERGENCY_MIN_BIN_POWER: float = 1e-4
    HOWL_EMERGENCY_STREAK_HOPS: int = 18
    # Both counters stop this far above their limit. A click spoils as many spectra in a row as
    # overlap; twice that leaves a reserve for a peak that flickers. Higher keeps a notch armed
    # longer after its tone has gone; of the values tried, 4 and 6 changed the golden data.
    HOWL_STREAK_MARGIN_HOPS: int = (
        2 * DspPrimitiveConstants.DEFAULT_STFT_SIZE // DspPrimitiveConstants.DEFAULT_STFT_HOP
    )

    # Start size of the work buffers.
    INITIAL_SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES

    # Error texts.
    MSG_HOP_QUEUE_LOSS: str = "Hop queue could not take or deliver every sample of the block"
    MSG_SETUP_FAILED: str = "Echo Cancelling could not set up its filters"
    MSG_INVALID_BOOL: str = "A switch of Echo Cancelling can only be on or off"
    MSG_INVALID_REF_DEVICE: str = "The speakers to listen to are not valid; choose them again"
    MSG_INVALID_TAIL: str = (
        f"The tail length must be between {MIN_TAIL_MS:g} and {MAX_TAIL_MS:g} ms"
    )
    MSG_INVALID_DELAY_MODE: str = "The delay alignment must be " + " or ".join(
        f"'{member.value}'" for member in AecDelayMode
    )
    MSG_INVALID_DELAY_MS: str = (
        f"The manual delay must be between {MIN_DELAY_MS:g} and {MAX_DELAY_MS:g} ms"
    )
    MSG_INVALID_STEP: str = (
        f"The adaptation step size must be between {MIN_STEP_SIZE:g} and {MAX_STEP_SIZE:g}"
    )
    MSG_INVALID_DTD: str = (
        f"The double-talk sensitivity must be between {MIN_DTD_SENS:g} and {MAX_DTD_SENS:g}"
    )
    MSG_INVALID_RES: str = (
        f"The residual echo suppression must be between {MIN_RES_DEPTH_DB:g} "
        f"and {MAX_RES_DEPTH_DB:g} dB"
    )
    MSG_INVALID_FLOOR: str = (
        f"The spectral gain floor must be between {MIN_GAIN_FLOOR_DB:g} "
        f"and {MAX_GAIN_FLOOR_DB:g} dB"
    )
    MSG_INVALID_STRENGTH: str = (
        f"The echo cancelling strength must be between {MIN_AEC_STRENGTH:g} "
        f"and {MAX_AEC_STRENGTH:g} %"
    )
    MSG_INVALID_DEREVERB_STRENGTH: str = (
        f"The dereverb strength must be between {MIN_DEREVERB_STRENGTH:g} "
        f"and {MAX_DEREVERB_STRENGTH:g} %"
    )
    MSG_INVALID_RT60: str = (
        f"The room decay (RT60) must be between {MIN_RT60_MS:g} and {MAX_RT60_MS:g} ms"
    )
    MSG_INVALID_EARLY: str = (
        f"The early reflection time must be between {MIN_EARLY_REFLECT_MS:g} "
        f"and {MAX_EARLY_REFLECT_MS:g} ms"
    )
