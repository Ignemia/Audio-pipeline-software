"""Canonical custom telemetry keys emitted by EchoCancellationNode."""


class AecTelemetryKeys:
    """Canonical custom telemetry keys emitted by EchoCancellationNode."""

    LOOPBACK_DBFS: str = "loopback_dbfs"
    LOOPBACK_ACTIVE: str = "loopback_active"
    ESTIMATED_DELAY_MS: str = "estimated_delay_ms"
    DELAY_LOCKED: str = "delay_locked"
    ERLE_DB: str = "erle_db"
    DTD_ACTIVE: str = "dtd_active"
    DEREVERB_REDUCTION_DB: str = "dereverb_reduction_db"
    DIVERGENCE_RESETS: str = "divergence_resets"
    AEC_STATE: str = "aec_state"
    HOWL_BINS_SUPPRESSED: str = "howl_bins_suppressed"

