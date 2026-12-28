"""IDspLogSink adapter forwarding DSP-library entries to the static RuntimeLog."""

from collections.abc import Mapping

from src.diagnostics.enums import RuntimeEventCategory, RuntimeLogSeverity
from src.diagnostics.runtime_log import RuntimeLog
from src.dsp_core import DspLogSeverity, IDspLogSink


class RuntimeLogDspSink(IDspLogSink):
    """Same severity filter as RuntimeLog; entries get the DSP category and a component field."""

    def m_is_enabled(self, severity: DspLogSeverity) -> bool:
        """Return True when RuntimeLog would keep this severity."""
        try:
            return RuntimeLog.s_IsEnabled(RuntimeLogSeverity(int(severity)))
        except Exception:
            return False
        finally:
            pass

    def m_write(
        self,
        severity: DspLogSeverity,
        component: str,
        message: str,
        exc: BaseException | None,
        fields: Mapping[str, object],
        stack_skip: int,
    ) -> bool:
        """Forward one entry; DspLog frames are skipped so the stack starts at the DSP caller."""
        try:
            merged: dict[str, object] = {}
            if component:
                merged["component"] = component
            merged.update(fields)
            is_deferred = stack_skip < 0  # the DSP contract for "no call stack"
            return RuntimeLog.s_Write(
                RuntimeLogSeverity(int(severity)),
                message,
                RuntimeEventCategory.DSP,
                merged,
                exc,
                0 if is_deferred else stack_skip + 1,
                location=RuntimeLog.LOCATION_DEFERRED if is_deferred else None,
            )
        except Exception:
            return False
        finally:
            pass
