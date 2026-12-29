"""One immutable runtime log entry, stamped inside the buffer lock."""

from dataclasses import dataclass
from typing import Any

from src.diagnostics.enums import RuntimeEventCategory
from src.dsp_core import DspLogSeverity


@dataclass(frozen=True, slots=True)
class RuntimeLogRecord:
    """Immutable log entry; seq and the two timestamps are assigned under the buffer lock."""

    m_seq: int
    m_wall_ns: int  # wall-clock time in nanoseconds since the epoch
    m_mono_ns: int
    m_severity: DspLogSeverity
    m_category: RuntimeEventCategory
    m_thread_name: str  # the logging thread
    m_location: str  # 'module:line function' of the caller
    m_message: str
    m_fields: dict[str, Any]
    m_stack: tuple[str, ...]  # formatted call stack or exception traceback fragments

    def m_sort_key(self) -> tuple[int, int]:
        """Return (mono_ns, seq): the order in which entries were added."""
        try:
            return (self.m_mono_ns, self.m_seq)
        except Exception:
            return (0, 0)
        finally:
            pass
