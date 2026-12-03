"""Compressor parameter and telemetry key catalogs."""


class CompressorParamKeys:
    """Canonical parameter keys matching mockup JSON state and schema."""

    THRESH: str = "thresh"
    RATIO: str = "ratio"
    KNEE: str = "knee"
    ATTACK: str = "attack"
    RELEASE: str = "release"
    LOOKAHEAD: str = "lookahead"
    MAKEUP: str = "makeup"
    WHISPER_BOOST: str = "whisperBoost"
    YELL_TAME: str = "yellTame"
    TARGET_VOL: str = "targetVol"
    DETECT_MODE: str = "detectMode"
    RMS_WINDOW_MS: str = "rmsWindowMs"
    SIDECHAIN_HPF_HZ: str = "sidechainHpfHz"
    AUTO_RELEASE: str = "autoRelease"


class CompressorTelemetryKeys:
    """Canonical telemetry custom_metrics keys emitted by CompressorNode."""

    INPUT_DBFS: str = "input_dbfs"
    OUTPUT_DBFS: str = "output_dbfs"
    GAIN_REDUCTION_DB: str = "gain_reduction_db"
    WHISPER_BOOST_DB: str = "whisper_boost_db"
    MAKEUP_DB: str = "makeup_db"
    TOTAL_GAIN_DB: str = "total_gain_db"
    MOMENTARY_LUFS: str = "momentary_lufs"
    IS_COMPRESSING: str = "is_compressing"
    IS_BOOSTING_WHISPERS: str = "is_boosting_whispers"
    DETECT_MODE: str = "detect_mode"
    EFFECTIVE_THRESH_DB: str = "effective_thresh_db"
    EFFECTIVE_RATIO: str = "effective_ratio"
    LATENCY_SAMPLES: str = "latency_samples"
    AUTO_RELEASE: str = "auto_release"
