"""Keys of manifest.json, which the debug API answers with too."""


class DebugSampleManifestKeys:
    """One name per manifest field; stored captures hold them, so a changed value loses them."""

    CAPTURE_ID: str = "capture_id"
    LABEL: str = "label"
    STATE: str = "state"
    CREATED_UTC: str = "created_utc"
    SECONDS: str = "seconds"
    SAMPLE_RATE: str = "sample_rate"
    TAPS: str = "taps"
    FRAMES_WRITTEN: str = "frames_written"
    INCOMPLETE: str = "incomplete"
    CONTEXT: str = "context"
    TELEMETRY: str = "telemetry"
    LOG_EXCERPT: str = "log_excerpt"
    ERROR: str = "error"
    WARNING: str = "warning"
