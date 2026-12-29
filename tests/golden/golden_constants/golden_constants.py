"""Constants for golden-vector geometry, tolerances, and file locations."""

from src.dsp_math import CurveType, LevelDetectMode
from src.dsp_nodes.compressor import CompressorParamKeys
from src.dsp_nodes.eq import EqConstants, EqParamKeys
from src.dsp_nodes.highpass import HpfConstants, HpfParamKeys, HpfSlopeOrder
from src.dsp_nodes.limiter import LimiterParamKeys, LimiterReactionMode


class GoldenConstants:
    """Constants for golden-vector geometry, tolerances, and file locations."""

    SAMPLE_RATE: int = 48000
    BLOCK: int = 128
    NODE_SAMPLES: int = 24000
    PRIM_SAMPLES: int = 4096
    SEED: int = 20261202
    REL_TOL: float = 1e-6
    ABS_TOL: float = 1e-7
    TELEMETRY_TOL: float = 1e-4
    STORE_FILE: str = "golden_vectors.npz"
    TELEMETRY_PREFIX: str = "telemetry__"
    OUT_PREFIX: str = "out__"
    SKIP_TELEMETRY_TOKENS: tuple = ("cpu", "time", "latency_us", "per_block")
    ECHO_DELAY_SAMPLES: int = 2400
    ECHO_GAIN: float = 0.5
    GATE_CASE: str = "node_gate"
    AEC_CASE: str = "node_aec"
    MIC_CASE: str = "node_mic_input"
    OUT_CASE: str = "node_virtual_output"
    MIC_VARIANT_CASE: str = "node_mic_input_invert"
    OUT_VARIANT_CASE: str = "node_virtual_output_capped"
    PASS_TRIM_CASE: str = "node_passthrough_trim_invert"
    PASS_TRIM_DB: float = 6.0
    MIC_VARIANT_TRIM_DB: float = -6.0
    OUT_VARIANT_GAIN_DB: float = -3.0
    OUT_VARIANT_CAP_DB: float = -12.0
    SPEECH_GATE_CASE: str = "node_speech_gate_heuristic"
    SPEECH_GATE_BACKEND_KEY: str = "backend"
    SPEECH_GATE_BACKEND_VALUE: str = "heuristic"
    SPEECH_GATE_SEGMENT: int = 8000
    HPF_PRESET_CASE_PREFIX: str = "node_hpf_preset_"
    HPF_RESONANT_CASE: str = "node_hpf_q2_24db"
    HPF_RESONANT_PARAMS: dict = {
        HpfParamKeys.CUTOFF: 120.0,
        HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_4.value,
        HpfParamKeys.Q_FACTOR: 2.0,
    }
    # The presets as recorded: the outputs belong to exactly these inputs.
    HPF_PRESETS: dict = {
        "close": {
            HpfParamKeys.CUTOFF: 85.0,
            HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_3.value,
            HpfParamKeys.Q_FACTOR: HpfConstants.DEFAULT_Q_FACTOR,
        },
        "far": {
            HpfParamKeys.CUTOFF: 65.0,
            HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_2.value,
            HpfParamKeys.Q_FACTOR: HpfConstants.DEFAULT_Q_FACTOR,
        },
        "heavy_desk": {
            HpfParamKeys.CUTOFF: 110.0,
            HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_4.value,
            HpfParamKeys.Q_FACTOR: HpfConstants.DEFAULT_Q_FACTOR,
        },
    }
    DENOISE_CASE: str = "denoise_identity"
    DENOISE_ENGINE_GAIN: float = 0.25
    DENOISE_LIMIT_DB: float = 12.0
    # The former "far" preset, spelled out: the recorded output belongs to exactly this input.
    EQ_FAR: dict = {
        EqParamKeys.BAND_COUNT: 10,
        EqParamKeys.FREQUENCIES: list(EqConstants.DEFAULT_FREQUENCIES),
        EqParamKeys.GAINS: [-6.0, 0.0, 5.5, 4.0, -5.0, -2.0, 3.0, 6.0, 2.0, -3.0],
        EqParamKeys.SLOPES: [0.0] * 10,
        EqParamKeys.SLOPE_MANUAL: [0] * 10,
    }
    EQ_CASES: dict = {
        "node_eq_flat": {},
        "node_eq_far": EQ_FAR,
        "node_eq_removal": {
            EqParamKeys.GAINS: [-18.0, 0.0, 0.0, -18.0, 0.0, 0.0, 6.0, 0.0, 0.0, 0.0],
        },
        "node_eq_arc": {**EQ_FAR, EqParamKeys.CURVE_TYPE: CurveType.ARC.value},
    }
    ARG_RECORD: str = "--record"
    ARG_APPEND: str = "--append"
    USAGE: str = "usage: python -m tests.golden.golden_recorder_cli [--record | --append]\n"
    MIC_TRIM_DB: float = 6.0
    OUT_GAIN_DB: float = 3.0
    DELAY_SAMPLES: int = 300
    DELAY_CAPACITY: int = 2048
    SOS_ROW: tuple = (0.2, 0.4, 0.2, 1.0, -0.3, 0.1)

    COMP_BASIC_CASE: str = "node_comp_basic"
    COMP_ADV_CASE: str = "node_comp_advanced"
    LIMITER_FAST_CASE: str = "node_limiter_fast"
    LIMITER_SMOOTH_CASE: str = "node_limiter_smooth"

    BURST_SEED_OFFSET: int = 4
    BURST_TONE_HZ: float = 220.0
    BURST_HARMONIC_WEIGHTS: tuple = (1.0, 0.5, 0.25)
    BURST_SEGMENT_SAMPLES: int = 6000
    BURST_QUIET_DBFS: float = -45.0
    BURST_LOUD_DBFS: float = -6.0
    BURST_TRANSIENT_DBFS: float = 0.0
    BURST_TRANSIENT_SAMPLES: int = 96
    BURST_NOISE_SIGMA: float = 0.002

    COMP_BASIC_WHISPER_BOOST_DB: float = 8.0
    COMP_BASIC_YELL_TAME_PCT: float = 70.0
    COMP_BASIC_TARGET_VOL_DB: float = -3.0
    COMP_BASIC_KNEE_DB: float = 9.0
    COMP_BASIC_RELEASE_MS: float = 140.0
    COMP_BASIC_SIDECHAIN_HPF_HZ: float = 120.0
    COMP_ADV_THRESH_DB: float = -24.0
    COMP_ADV_RATIO: float = 4.0
    COMP_ADV_KNEE_DB: float = 8.0
    COMP_ADV_ATTACK_MS: float = 8.0
    COMP_ADV_RELEASE_MS: float = 120.0
    COMP_ADV_LOOKAHEAD_MS: float = 1.5
    COMP_ADV_MAKEUP_DB: float = 4.0
    COMP_ADV_RMS_WINDOW_MS: float = 15.0
    COMP_ADV_SIDECHAIN_HPF_HZ: float = 80.0

    LIMITER_FAST_CEILING_DB: float = -1.0
    LIMITER_FAST_RELEASE_MS: float = 35.0
    LIMITER_FAST_LOOKAHEAD_MS: float = 1.5
    LIMITER_FAST_HOLD_MS: float = 0.5
    LIMITER_SMOOTH_CEILING_DB: float = -3.0
    LIMITER_SMOOTH_RELEASE_MS: float = 90.0
    LIMITER_SMOOTH_LOOKAHEAD_MS: float = 3.0
    LIMITER_SMOOTH_HOLD_MS: float = 1.0

    COMP_BASIC_PARAMS: dict = {
        CompressorParamKeys.WHISPER_BOOST: COMP_BASIC_WHISPER_BOOST_DB,
        CompressorParamKeys.YELL_TAME: COMP_BASIC_YELL_TAME_PCT,
        CompressorParamKeys.TARGET_VOL: COMP_BASIC_TARGET_VOL_DB,
        CompressorParamKeys.KNEE: COMP_BASIC_KNEE_DB,
        CompressorParamKeys.RELEASE: COMP_BASIC_RELEASE_MS,
        CompressorParamKeys.SIDECHAIN_HPF_HZ: COMP_BASIC_SIDECHAIN_HPF_HZ,
        CompressorParamKeys.DETECT_MODE: LevelDetectMode.RMS.value,
        CompressorParamKeys.AUTO_RELEASE: True,
    }
    COMP_ADV_PARAMS: dict = {
        CompressorParamKeys.THRESH: COMP_ADV_THRESH_DB,
        CompressorParamKeys.RATIO: COMP_ADV_RATIO,
        CompressorParamKeys.KNEE: COMP_ADV_KNEE_DB,
        CompressorParamKeys.ATTACK: COMP_ADV_ATTACK_MS,
        CompressorParamKeys.RELEASE: COMP_ADV_RELEASE_MS,
        CompressorParamKeys.LOOKAHEAD: COMP_ADV_LOOKAHEAD_MS,
        CompressorParamKeys.MAKEUP: COMP_ADV_MAKEUP_DB,
        CompressorParamKeys.RMS_WINDOW_MS: COMP_ADV_RMS_WINDOW_MS,
        CompressorParamKeys.SIDECHAIN_HPF_HZ: COMP_ADV_SIDECHAIN_HPF_HZ,
        CompressorParamKeys.DETECT_MODE: LevelDetectMode.PEAK.value,
        CompressorParamKeys.AUTO_RELEASE: False,
    }
    LIMITER_FAST_PARAMS: dict = {
        LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
        LimiterParamKeys.CEILING: LIMITER_FAST_CEILING_DB,
        LimiterParamKeys.RELEASE: LIMITER_FAST_RELEASE_MS,
        LimiterParamKeys.LOOKAHEAD: LIMITER_FAST_LOOKAHEAD_MS,
        LimiterParamKeys.HOLD_MS: LIMITER_FAST_HOLD_MS,
        LimiterParamKeys.TRUE_PEAK: True,
        LimiterParamKeys.AUTO_RELEASE: True,
    }
    LIMITER_SMOOTH_PARAMS: dict = {
        LimiterParamKeys.REACTION_MODE: LimiterReactionMode.SMOOTH.value,
        LimiterParamKeys.CEILING: LIMITER_SMOOTH_CEILING_DB,
        LimiterParamKeys.RELEASE: LIMITER_SMOOTH_RELEASE_MS,
        LimiterParamKeys.LOOKAHEAD: LIMITER_SMOOTH_LOOKAHEAD_MS,
        LimiterParamKeys.HOLD_MS: LIMITER_SMOOTH_HOLD_MS,
        LimiterParamKeys.TRUE_PEAK: False,
        LimiterParamKeys.AUTO_RELEASE: False,
    }
