"""Routes and messages of the /api/debug endpoints (only present with --dev / --telemetry)."""

from src.diagnostics import DebugSampleManifestKeys


class DebugRouteConstants:
    """Routes and messages of the /api/debug endpoints."""

    ROUTE_STATUS: str = "/api/debug/status"
    ROUTE_LOG_TAIL: str = "/api/debug/log/tail"
    ROUTE_LOG_TAIL_LINES: str = "/api/debug/log/tail/<lines>"
    ROUTE_MARK: str = "/api/debug/mark"
    ROUTE_SAMPLES: str = "/api/debug/samples"
    ROUTE_SAMPLE: str = "/api/debug/samples/<capture_id>"
    PARAM_LINES: str = "lines"
    PARAM_CAPTURE_ID: str = "capture_id"
    KEY_NOTE: str = "note"
    KEY_TAPS: str = "taps"
    KEY_SECONDS: str = "seconds"
    KEY_LABEL: str = "label"
    SUMMARY_KEYS: tuple[str, ...] = (
        DebugSampleManifestKeys.CAPTURE_ID,
        DebugSampleManifestKeys.LABEL,
        DebugSampleManifestKeys.STATE,
        DebugSampleManifestKeys.CREATED_UTC,
        DebugSampleManifestKeys.SECONDS,
        DebugSampleManifestKeys.TAPS,
        DebugSampleManifestKeys.ERROR,
    )
    MARK_MAX_CHARS: int = 500
    DEFAULT_CAPTURE_SECONDS: float = 5.0
    STATUS_CAPTURE_COUNT: int = 5
    MSG_STATUS: str = "Debug probe status"
    MSG_MARK_REQUIRED: str = f"note is required (1-{MARK_MAX_CHARS} characters)"
    MSG_TAPS_REQUIRED: str = "taps must be a list of node ids (plus optional 'raw')"
    MSG_SECONDS_NUMBER: str = "seconds must be a number"
    MSG_CAPTURE_ARMED: str = "Capture armed; poll GET /api/debug/samples/<capture_id>"
    MSG_NO_LOG: str = "No log file has been written yet"
    MSG_LINES_INVALID: str = "lines must be a positive integer"
    MSG_LOG_TAIL: str = "Log tail"
    MSG_MARK_WRITTEN: str = "Mark written"
    MSG_CAPTURES_DISABLED: str = "Captures are not enabled"
    MSG_CAPTURES: str = "Captures"
    MSG_CAPTURE: str = "Capture"
