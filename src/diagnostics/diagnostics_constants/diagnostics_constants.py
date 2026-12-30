"""Flags, directory names, caps and rates of the runtime log and the debug probes."""


class DiagnosticsConstants:
    """Flags, directory names, caps and rates of the runtime log and the debug probes."""

    FLAG_DEV: str = "--dev"
    FLAG_TELEMETRY: str = "--telemetry"
    FLAG_DEBUG_DIR: str = "--debug-dir"
    DEST_DEV: str = "dev"
    DEST_TELEMETRY: str = "telemetry"
    DEST_DEBUG_DIR: str = "debug_dir"
    ENV_DEBUG_DIR: str = "SIMPLY_VOICE_DEBUG_DIR"
    FORMER_ENV_DEBUG_DIR: str = "RESONANT_AUDIO_DEBUG_DIR"  # read when the new one is not set
    DEFAULT_DIR_NAME: str = "debug_probes"
    LOGS_SUBDIR: str = "logs"
    TELEMETRY_SUBDIR: str = "telemetry"
    SAMPLES_SUBDIR: str = "samples"

    RUN_STAMP_FORMAT: str = "%Y%m%d-%H%M%S"  # UTC, in the names of one run's files
    RUN_FILE_PATTERN: str = r"^run-(\d{8}-\d{6})\."  # a log or trace; the group is its stamp
    RUNS_KEPT: int = 20  # logs and traces of older runs are deleted at the start

    TRACE_RATE_HZ: float = 10.0

    TELEMETRY_RISK_NOTICE: str = "EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK"
    HELP_DEV: str = (
        "Developer mode: keep every log severity (default keeps only DEBUG, ERROR and CRITICAL) "
        "and enable /api/debug status, log tail and mark"
    )
    HELP_TELEMETRY: str = (
        f"[{TELEMETRY_RISK_NOTICE}] Write a {TRACE_RATE_HZ:g} Hz telemetry trace and allow "
        "agent-requested "
        "audio captures into the untracked debug directory; adds work to the audio path and "
        "stores recordings of your voice and room unencrypted. Development machines only"
    )
    HELP_DEBUG_DIR: str = (
        f"Directory for debug logs, telemetry traces and captures (default: ./{DEFAULT_DIR_NAME})"
    )

    FLUSH_INTERVAL_S: float = 10.0
    BUFFER_CAPACITY: int = 100_000
    BUFFER_ERROR_RESERVE: int = 10_000  # errors that fit above the capacity
    EARLY_FLUSH_THRESHOLD: int = 20_000
    STACK_MAX_FRAMES: int = 16
    FIELD_MAX_CHARS: int = 4096
    LOG_WRITE_WAIT_S: float = 2.0  # wait for another thread's write, or the last at closing
    MSG_LOG_THREAD_STUCK: str = "The thread that writes the log did not end in time"
    MSG_LOG_BUSY: str = "The log is still busy with a write, so its newest entries are not on disk"
    MSG_ENTRIES_DROPPED: str = "The log could not be written for a while and lost entries"
    LOG_MAX_BYTES: int = 10_485_760
    LOG_BACKUP_COUNT: int = 4

    TRACE_MAX_BYTES: int = 52_428_800

    CAPTURE_MIN_SECONDS: float = 1.0
    CAPTURE_MAX_SECONDS: float = 300.0  # user 2026-12-13: 5 min windows catch rare events (KD-018)
    TRACE_RECENT_CAPACITY: int = int((CAPTURE_MAX_SECONDS + 10.0) * TRACE_RATE_HZ)  # KD-035
    CAPTURE_MAX_TAPS: int = 8
    CAPTURE_TIMEOUT_MARGIN_S: float = 5.0
    CAPTURE_POLL_S: float = 0.05
    CAPTURE_LOG_PREROLL_S: float = 30.0
    CAPTURE_LOG_MAX_ENTRIES: int = 500
    GC_PAUSE_WARN_MS: float = 2.0
    CPU_WARN_PCT: float = 90.0
    SAMPLES_MAX_TOTAL_BYTES: int = 524_288_000
    DEBUG_MAX_TOTAL_BYTES: int = SAMPLES_MAX_TOTAL_BYTES + RUNS_KEPT * (
        LOG_MAX_BYTES * (LOG_BACKUP_COUNT + 1) + TRACE_MAX_BYTES
    )

    LIBRARIES: tuple[str, ...] = ("numpy", "scipy", "sounddevice")
    # one module, three packages: which one is installed depends on the system and the setup
    ONNXRUNTIME_PACKAGES: tuple[str, ...] = (
        "onnxruntime",
        "onnxruntime-directml",
        "onnxruntime-windowsml",
    )
    TAIL_DEFAULT_LINES: int = 200
    TAIL_MAX_LINES: int = 2000
    ENGINE_PROBE_INTERVAL_S: float = 0.25
    PROBE_REPEAT_INTERVAL_S: float = 10.0  # an error that goes on is written this often
    PROBE_LOCATION: str = "engine:0 status-probe"  # its errors are not about the probe's code
    RT_EVENT_MAX_PER_S: int = 10
