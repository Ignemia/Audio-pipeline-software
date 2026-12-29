"""Constants, flags, bounds, and messages for the offline node CLI runner."""

from src.dsp_cli.enums import BitDepth
from src.dsp_core import DspBaseConstants, NodeConfigMode


class CliConstants:
    """Flag names, defaults, bounds, and user-facing messages."""

    PROG_DESCRIPTION: str = "Run one Simply Voice DSP node offline on a WAV recording."
    FLAG_INPUT: tuple[str, str] = ("-i", "--input")
    FLAG_OUTPUT: tuple[str, str] = ("-o", "--output")
    FLAG_PARAMS: tuple[str, str] = ("-p", "--params")
    FLAG_REFERENCE: tuple[str, str] = ("-r", "--reference")
    FLAG_BLOCK: str = "--block"
    FLAG_BIT_DEPTH: str = "--bit-depth"
    FLAG_REPORT: str = "--report"
    FLAG_OVERWRITE: str = "--overwrite"
    FLAG_VERBOSE: str = "--verbose"
    HELP_INPUT: str = "Input WAV file"
    HELP_OUTPUT: str = "Output WAV file (refuses to overwrite unless --overwrite)"
    HELP_PARAMS: str = (
        "Settings JSON: flat parameter object, per-node object, or full app settings.json"
    )
    HELP_REFERENCE: str = (
        "Reference WAV for reference-aware nodes (e.g. speaker loopback for echo cancelling)"
    )
    HELP_BLOCK: str = "Block size in samples (default matches live pipeline)"
    BIT_DEPTH_CHOICES: str = ", ".join(depth.value for depth in BitDepth)
    HELP_BIT_DEPTH: str = f"Output encoding, one of: {BIT_DEPTH_CHOICES}"
    HELP_REPORT: str = "Write a JSON report (levels, telemetry, settings used)"
    HELP_OVERWRITE: str = "Allow replacing an existing output or report file"
    HELP_VERBOSE: str = "Print every DSP log entry and real-time event to stderr"
    DEFAULT_BLOCK: int = DspBaseConstants.DEFAULT_BUFFER_SIZE
    MIN_BLOCK: int = 16
    MAX_BLOCK: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    DEFAULT_BIT_DEPTH: str = BitDepth.FLOAT32.value
    SETTINGS_NODES_KEY: str = "nodes"
    SETTINGS_VERSION_KEY: str = "schema_version"
    SETTINGS_PARAMS_KEY: str = "params"
    SETTINGS_ENABLED_KEY: str = "enabled"
    SETTINGS_BYPASSED_KEY: str = "bypassed"
    SETTINGS_MODE_KEY: str = "mode"
    SETTINGS_PRESET_KEY: str = "active_preset"
    # parameters that choose other values, in the order in which they are applied
    SETTINGS_MACRO_KEYS: tuple[str, ...] = ("preset", "sensitivity")
    SETTINGS_META_KEYS: tuple[str, ...] = (
        SETTINGS_ENABLED_KEY,
        SETTINGS_BYPASSED_KEY,
        SETTINGS_MODE_KEY,
        SETTINGS_PRESET_KEY,
    )
    PCM24_BYTES: int = 3
    PCM32_BYTES: int = 4  # a 24-bit value is held in an int32
    JSON_INDENT: int = 2
    ENCODING: str = "utf-8"
    SETTINGS_ENCODING: str = "utf-8-sig"  # Windows PowerShell 5.1 writes a byte order mark
    MSG_INPUT_MISSING: str = "Input file not found"
    MSG_OUTPUT_EXISTS: str = "Output file already exists (use --overwrite)"
    MSG_REPORT_CLASH: str = "Report path is also a file this run reads or writes"
    MSG_OUTPUT_DIR_MISSING: str = "Output directory does not exist"
    MSG_REFERENCE_MISSING: str = "Reference file not found"
    MSG_BLOCK_RANGE: str = "Block size outside allowed range"
    MSG_BIT_DEPTH: str = f"Unknown bit depth (use one of: {BIT_DEPTH_CHOICES})"
    MSG_SETTINGS_UNREADABLE: str = "Settings file is not readable JSON"
    MSG_SETTINGS_SHAPE: str = "Settings JSON must be an object"
    MSG_SETTINGS_OLD_VERSION: str = (
        "The app settings file has an older schema_version, so its values may mean something "
        "else now; start the app with it once, or export the settings again"
    )
    MSG_SETTINGS_NODE_MISSING: str = "App settings file has no entry for node"
    MSG_SETTINGS_INVALID_PARAM: str = "Parameter rejected by node"
    MSG_SETTINGS_INVALID_FLAG: str = "'enabled' and 'bypassed' must be true or false"
    MSG_SETTINGS_UNKNOWN_KEY: str = "Unknown parameter(s)"
    MSG_SETTINGS_VALID_KEYS: str = "Valid parameters"
    MSG_SETTINGS_INVALID_MODE: str = "Mode must be " + " or ".join(
        f"'{mode.value}'" for mode in NodeConfigMode
    )
    MSG_WAV_UNREADABLE: str = "Cannot read WAV file"
    MSG_WAV_UNSUPPORTED: str = "Unsupported WAV encoding"
    MSG_WAV_WRITE: str = "Cannot write WAV file"
    MSG_REPORT_WRITE: str = "Cannot write report file"
    MSG_RATE_UNSUPPORTED: str = "Sample rate is outside the node-supported range"
    MSG_REF_RATE_MISMATCH: str = "Reference sample rate differs from input"
    MSG_NON_FINITE: str = "Node produced non-finite samples"
    MSG_NODE_FAILED: str = "Node failed while processing"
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

