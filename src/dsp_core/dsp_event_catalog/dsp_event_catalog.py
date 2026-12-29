"""Code -> (severity, message template) table shared by the host drain and the offline CLI."""

from src.dsp_core.enums import DspEventCode, DspLogSeverity


class DspEventCatalog:
    """Pure data: templates use {first_value} and {second_value}, an event's two numbers."""

    ENTRIES: dict[int, tuple[DspLogSeverity, str]] = {
        int(DspEventCode.NODE_EXCEPTION): (
            DspLogSeverity.ERROR,
            "exception in m_process (failure #{first_value:.0f})",
        ),
        int(DspEventCode.NODE_TRIPPED): (
            DspLogSeverity.ERROR,
            "circuit breaker tripped after {first_value:.0f} consecutive failures, node bypassed",
        ),
        int(DspEventCode.SCRATCH_REALLOCATED): (
            DspLogSeverity.INFO,
            (
                "scratch buffer grew {first_value:.0f} -> {second_value:.0f} samples "
                "on the audio thread"
            ),
        ),
        int(DspEventCode.GATE_OPENED): (
            DspLogSeverity.INFO,
            "gate opened (input {first_value:.1f} dBFS, open threshold {second_value:.1f} dBFS)",
        ),
        int(DspEventCode.GATE_CLOSED): (
            DspLogSeverity.INFO,
            "gate closed (input {first_value:.1f} dBFS, open threshold {second_value:.1f} dBFS)",
        ),
        int(DspEventCode.SPEECH_GATE_OPENED): (
            DspLogSeverity.INFO,
            (
                "speech gate opened (speech probability {first_value:.2f}, "
                "input {second_value:.1f} dBFS)"
            ),
        ),
        int(DspEventCode.SPEECH_GATE_CLOSED): (
            DspLogSeverity.INFO,
            (
                "speech gate closed (speech probability {first_value:.2f}, "
                "input {second_value:.1f} dBFS)"
            ),
        ),
        int(DspEventCode.MODEL_RESET_FAILED): (
            DspLogSeverity.WARNING,
            "the noise removal model kept its old state",
        ),
        int(DspEventCode.SLOPE_CHANGE_FAILED): (
            DspLogSeverity.WARNING,
            "the change to filter order {first_value:.0f} could not start; it is tried again",
        ),
    }
    UNKNOWN_TEMPLATE: str = "unknown DSP event {code}"

    @staticmethod
    def s_Get(code: int) -> tuple[DspLogSeverity, str]:
        """Return the severity and template of an event code (WARNING for unknown codes)."""
        try:
            entry = DspEventCatalog.ENTRIES.get(code)
            if entry is not None:
                return entry
            return (DspLogSeverity.WARNING, DspEventCatalog.UNKNOWN_TEMPLATE)
        except Exception:
            return (DspLogSeverity.WARNING, DspEventCatalog.UNKNOWN_TEMPLATE)
        finally:
            pass
