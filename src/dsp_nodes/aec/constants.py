"""AEC Constants.."""




class AecConstants:
    """Bounds, filter geometry, thresholds, presets, and messages for EchoCancellationNode."""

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

    PERCENT_DIVISOR: float = 100.0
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
