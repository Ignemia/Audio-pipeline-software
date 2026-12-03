"""Constants, exit codes, and messages for the offline node CLI runner."""

from enum import Enum


class CliExitCode(Enum):
    """Process exit codes returned by NodeCliRunner."""

    OK = 0
    USAGE = 2
    SETTINGS = 3
    AUDIO_IO = 4
    PROCESSING = 5


class BitDepth(Enum):
    """Output WAV encodings."""

    PCM16 = "16"
    PCM24 = "24"
    FLOAT32 = "32f"


class CliConstants:
    """Flag names, defaults, bounds, and user-facing messages."""

    PROG_DESCRIPTION: str = "Run one ResonantAudio DSP node offline on a WAV recording."
    FLAG_INPUT: tuple = ("-i", "--input")
    FLAG_OUTPUT: tuple = ("-o", "--output")
    FLAG_PARAMS: tuple = ("-p", "--params")
    FLAG_REFERENCE: tuple = ("-r", "--reference")
    FLAG_BLOCK: str = "--block"
    FLAG_BIT_DEPTH: str = "--bit-depth"
    FLAG_REPORT: str = "--report"
    FLAG_OVERWRITE: str = "--overwrite"
    HELP_INPUT: str = "Input WAV file"
    HELP_OUTPUT: str = "Output WAV file (refuses to overwrite unless --overwrite)"
    HELP_PARAMS: str = (
        "Settings JSON: flat parameter object, per-node object, or full app settings.json"
    )
    HELP_REFERENCE: str = "Reference WAV for reference-aware nodes (e.g. AEC speaker loopback)"
    HELP_BLOCK: str = "Block size in samples (default matches live pipeline)"
    HELP_BIT_DEPTH: str = "Output encoding: 16, 24 or 32f"
    HELP_REPORT: str = "Write a JSON report (levels, telemetry, settings used)"
    HELP_OVERWRITE: str = "Allow replacing an existing output file"
    DEFAULT_BLOCK: int = 128
    MIN_BLOCK: int = 16
    MAX_BLOCK: int = 8192
    DEFAULT_BIT_DEPTH: str = BitDepth.FLOAT32.value
    SETTINGS_NODES_KEY: str = "nodes"
    SETTINGS_PARAMS_KEY: str = "params"
    SETTINGS_ENABLED_KEY: str = "enabled"
    SETTINGS_BYPASSED_KEY: str = "bypassed"
    SETTINGS_MODE_KEY: str = "mode"
    SETTINGS_META_KEYS: tuple = ("enabled", "bypassed", "mode", "active_preset")
    MODE_BASIC: str = "basic"
    MODE_ADVANCED: str = "adv"
    PCM16_SCALE: float = 32767.0
    PCM16_DIVISOR: float = 32768.0
    PCM24_SCALE: float = 8388607.0
    PCM24_BYTES: int = 3
    PCM32_DIVISOR: float = 2147483648.0
    PCM8_OFFSET: float = 128.0
    PCM8_DIVISOR: float = 128.0
    WAV_PCM_SUFFIX: str = ".wav"
    JSON_INDENT: int = 2
    ENCODING: str = "utf-8"
    MSG_INPUT_MISSING: str = "Input file not found"
    MSG_OUTPUT_EXISTS: str = "Output file already exists (use --overwrite)"
    MSG_OUTPUT_DIR_MISSING: str = "Output directory does not exist"
    MSG_REFERENCE_MISSING: str = "Reference file not found"
    MSG_BLOCK_RANGE: str = "Block size outside allowed range"
    MSG_BIT_DEPTH: str = "Unknown bit depth (use 16, 24 or 32f)"
    MSG_SETTINGS_UNREADABLE: str = "Settings file is not readable JSON"
    MSG_SETTINGS_SHAPE: str = "Settings JSON must be an object"
    MSG_SETTINGS_NODE_MISSING: str = "App settings file has no entry for node"
    MSG_SETTINGS_INVALID_PARAM: str = "Parameter rejected by node"
    MSG_SETTINGS_UNKNOWN_KEY: str = "Unknown parameter(s)"
    MSG_SETTINGS_VALID_KEYS: str = "Valid parameters"
    MSG_SETTINGS_INVALID_MODE: str = "Mode must be 'basic' or 'adv'"
    MSG_WAV_UNREADABLE: str = "Cannot read WAV file"
    MSG_WAV_UNSUPPORTED: str = "Unsupported WAV encoding"
    MSG_WAV_WRITE: str = "Cannot write WAV file"
    MSG_RATE_UNSUPPORTED: str = "Sample rate is outside the node-supported range"
    MSG_REF_RATE_MISMATCH: str = "Reference sample rate differs from input"
    MSG_NODE_FAILED: str = "Node rejected sample rate"
    MSG_NON_FINITE: str = "Node produced non-finite samples"
    MSG_REF_MISSING_WARNING: str = (
        "Node expects a reference signal (-r) but none was given; audio passes through unprocessed"
    )
    MSG_BYPASSED_WARNING: str = (
        "Node is disabled in the settings file; audio passes through unchanged"
    )
    MSG_REF_UNUSED_WARNING: str = "Reference ignored: node is not reference-aware"
    SUMMARY_TEMPLATE: str = (
        "{node}: {frames} frames x {channels} ch @ {rate} Hz | "
        "in peak {in_peak:.2f} dBFS rms {in_rms:.2f} dBFS | "
        "out peak {out_peak:.2f} dBFS rms {out_rms:.2f} dBFS -> {path}"
    )
    WARNING_PREFIX: str = "warning: "
    ERROR_PREFIX: str = "error: "
