"""Calibrated vocal compressor bounds, defaults, macro coefficients, and messages.

References:
- docs/dsp_research/compressor_and_limiter.md (§3, §7.2-§7.6, §8)
- docs/dsp_research/compressor_node_validation.md (§2-§4)
"""

from src.dsp_core import DspBaseConstants


class CompressorConstants:
    """Bounds, calibrated balanced defaults, upward/PDR timing, and validation messages."""

    DEFAULT_NAME: str = "Compressor"

    MIN_THRESH_DB: float = -60.0
    MAX_THRESH_DB: float = 0.0
    MIN_RATIO: float = 1.0
    MAX_RATIO: float = 20.0
    MIN_KNEE_DB: float = 0.0
    MAX_KNEE_DB: float = 20.0
    MIN_ATTACK_MS: float = 0.5
    MAX_ATTACK_MS: float = 100.0
    MIN_RELEASE_MS: float = 10.0
    MAX_RELEASE_MS: float = 1000.0
    MIN_LOOKAHEAD_MS: float = 0.0
    MAX_LOOKAHEAD_MS: float = 5.0
    MIN_MAKEUP_DB: float = -12.0
    MAX_MAKEUP_DB: float = 24.0
    MIN_WHISPER_BOOST_DB: float = 0.0
    MAX_WHISPER_BOOST_DB: float = 12.0
    MIN_YELL_TAME_PCT: float = 0.0
    MAX_YELL_TAME_PCT: float = 100.0
    MIN_TARGET_VOL_DB: float = -12.0
    MAX_TARGET_VOL_DB: float = 12.0
    MIN_RMS_WINDOW_MS: float = 2.0
    MAX_RMS_WINDOW_MS: float = 30.0
    MIN_SIDECHAIN_HPF_HZ: float = 0.0
    MAX_SIDECHAIN_HPF_HZ: float = 250.0

    DEFAULT_THRESH_DB: float = -20.0
    DEFAULT_RATIO: float = 3.5
    DEFAULT_KNEE_DB: float = 6.0
    DEFAULT_ATTACK_MS: float = 12.0
    DEFAULT_RELEASE_MS: float = 100.0
    DEFAULT_LOOKAHEAD_MS: float = 0.0
    DEFAULT_MAKEUP_DB: float = 2.5
    DEFAULT_WHISPER_BOOST_DB: float = 4.5
    DEFAULT_YELL_TAME_PCT: float = 45.0
    DEFAULT_TARGET_VOL_DB: float = 0.0
    DEFAULT_RMS_WINDOW_MS: float = 10.0
    DEFAULT_SIDECHAIN_HPF_HZ: float = 100.0
    DEFAULT_AUTO_RELEASE: bool = True

    # Detector-only high-pass against rumble and plosives (compressor_and_limiter.md §3.1)
    SC_HPF_ORDER: int = 2
    SC_HPF_MIN_ACTIVE_HZ: float = 5.0

    # Upward compression, the whisper lift (§3.6): slow RMS window, activation threshold, then
    # full lift above FLOOR that tapers to none at CUTOFF (room noise), slow in and fast out
    UPWARD_RMS_WINDOW_MS: float = 28.0
    UPWARD_THRESH_DB: float = -24.0
    UPWARD_FLOOR_DB: float = -50.0
    UPWARD_CUTOFF_DB: float = -60.0
    UPWARD_ATTACK_IN_MS: float = 80.0
    UPWARD_RELEASE_OUT_MS: float = 10.0
    UPWARD_MIN_RATIO: float = 1.0

    # PDR = program-dependent release (§3.5): a second, slow release stage charges over
    # CHARGE_RATIO x release (at least CHARGE_MIN) and lets go over SLOW_RATIO x release
    PDR_CHARGE_MIN_MS: float = 35.0
    PDR_CHARGE_RATIO: float = 0.5
    PDR_SLOW_RATIO: float = 4.5

    # Basic macros (§7.2). Yell tame t in percent, f = t / 100: threshold = BASE - SLOPE * t dB,
    # ratio = BASE + LIN * f + QUAD * f * f (LIN and QUAD are the linear and squared terms),
    # attack = BASE - SPAN * f ms. Upward ratio = 1 + SLOPE * whisper boost in dB. Makeup =
    # WEIGHT x the gain reduction at NOMINAL_SPEECH_REF + BIAS + target volume, clamped
    BASIC_PCT_DIVISOR: float = 100.0
    BASIC_THRESH_BASE_DB: float = -16.0
    BASIC_THRESH_SLOPE_DB: float = 0.06
    BASIC_RATIO_BASE: float = 2.0
    BASIC_RATIO_LIN: float = 2.0
    BASIC_RATIO_QUAD: float = 4.0
    BASIC_ATTACK_BASE_MS: float = 22.0
    BASIC_ATTACK_SPAN_MS: float = 18.0
    BASIC_UPWARD_RATIO_SLOPE: float = 0.20
    BASIC_MAKEUP_GR_WEIGHT: float = 0.75
    BASIC_MAKEUP_BIAS_DB: float = 1.5
    BASIC_MAKEUP_MAX_DB: float = 18.0
    NOMINAL_SPEECH_REF_DBFS: float = -18.0

    INITIAL_SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    MAX_DELAY_SAMPLES: int = 2048
    MAKEUP_SMOOTH_MS: float = 5.0  # until 63 % of a step; no step within the limits clicks
    LOOKAHEAD_FADE_MS: float = 20.0  # blend of the old and the new delay, like a bypass
    LEVEL_CEIL_DB: float = 48.0
    LEVEL_FLOOR_DB: float = DspBaseConstants.SILENCE_DBFS
    ACTIVE_GR_THRESHOLD_DB: float = 0.05
    ACTIVE_UPWARD_THRESHOLD_DB: float = 0.05
    MIN_TAPER_SPAN_DB: float = 1e-6  # keeps the upward taper division finite

    MSG_INVALID_THRESH: str = (
        f"The compression threshold must be between {MIN_THRESH_DB:g} and {MAX_THRESH_DB:g} dBFS"
    )
    MSG_INVALID_RATIO: str = (
        f"The compression ratio must be between {MIN_RATIO:g} and {MAX_RATIO:g}"
    )
    MSG_INVALID_KNEE: str = (
        f"The knee width must be between {MIN_KNEE_DB:g} and {MAX_KNEE_DB:g} dB"
    )
    MSG_INVALID_ATTACK: str = (
        f"The compressor attack must be between {MIN_ATTACK_MS:g} and {MAX_ATTACK_MS:g} ms"
    )
    MSG_INVALID_RELEASE: str = (
        f"The compressor release must be between {MIN_RELEASE_MS:g} and {MAX_RELEASE_MS:g} ms"
    )
    MSG_INVALID_LOOKAHEAD: str = (
        f"The look-ahead must be between {MIN_LOOKAHEAD_MS:g} and {MAX_LOOKAHEAD_MS:g} ms"
    )
    MSG_INVALID_MAKEUP: str = (
        f"The makeup gain must be between {MIN_MAKEUP_DB:g} and {MAX_MAKEUP_DB:g} dB"
    )
    MSG_INVALID_WHISPER_BOOST: str = (
        f"The boost of whispers must be between {MIN_WHISPER_BOOST_DB:g} "
        f"and {MAX_WHISPER_BOOST_DB:g} dB"
    )
    MSG_INVALID_YELL_TAME: str = (
        f"The limit of yells must be between {MIN_YELL_TAME_PCT:g} and {MAX_YELL_TAME_PCT:g} %"
    )
    MSG_INVALID_TARGET_VOL: str = (
        f"The target volume must be between {MIN_TARGET_VOL_DB:g} and {MAX_TARGET_VOL_DB:g} dB"
    )
    MSG_INVALID_DETECT_MODE: str = "The level detector must be 'RMS' or 'Peak'"
    MSG_INVALID_RMS_WINDOW: str = (
        f"The RMS window must be between {MIN_RMS_WINDOW_MS:g} and {MAX_RMS_WINDOW_MS:g} ms"
    )
    MSG_INVALID_SC_HPF: str = (
        f"The sidechain high-pass must be between {MIN_SIDECHAIN_HPF_HZ:g} "
        f"and {MAX_SIDECHAIN_HPF_HZ:g} Hz"
    )

