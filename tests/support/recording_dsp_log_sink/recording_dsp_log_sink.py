"""IDspLogSink test double recording every delivered entry and the delivering thread."""

import threading
from collections.abc import Mapping

from src.dsp_core import DspLogSeverity, IDspLogSink


class RecordingDspLogSink(IDspLogSink):
    """Accepts every severity and records (severity, component, message, stack_skip, thread)."""

    def __init__(self) -> None:
        """Create the empty recording sink."""
        try:
            self.m_entries: list[tuple[DspLogSeverity, str, str, int, str]] = []
        except Exception:
            raise
        finally:
            pass

    def m_is_enabled(self, severity: DspLogSeverity) -> bool:
        """Accept every severity."""
        try:
            return severity is not None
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
        """Record the entry."""
        try:
            _ = (exc, fields)
            self.m_entries.append(
                (severity, component, message, stack_skip, threading.current_thread().name)
            )
            return True
        except Exception:
            return False
        finally:
            pass
