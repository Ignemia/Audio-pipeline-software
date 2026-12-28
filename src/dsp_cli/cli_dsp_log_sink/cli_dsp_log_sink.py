"""Offline-runner log sink: control-thread entries and ring events go to stderr."""

import sys
import traceback
from collections.abc import Mapping

from src.dsp_core import (
    DspEventCatalog,
    DspEventCode,
    DspLog,
    DspLogSeverity,
    IDspLogSink,
)


class CliDspLogSink(IDspLogSink):
    """Quiet mode prints ERROR and above; verbose mode prints every severity and event."""

    DRAIN_BATCH: int = 4096
    PREFIX: str = "[dsp] "

    def __init__(self, verbose: bool = False) -> None:
        """Create the sink; verbose=True keeps every severity."""
        try:
            self.__m_verbose: bool = verbose
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Emit(line: str) -> bool:
        """Write one line to stderr."""
        try:
            sys.stderr.write(f"{CliDspLogSink.PREFIX}{line}\n")
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_enabled(self, severity: DspLogSeverity) -> bool:
        """Verbose keeps everything; otherwise only ERROR and above."""
        try:
            return self.__m_verbose or severity >= DspLogSeverity.ERROR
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
        """Print one control-thread entry (the offline run is not real-time)."""
        try:
            _ = stack_skip
            who = f" {component}:" if component else ""
            extra = "".join(f" {k}={v!r}" for k, v in fields.items())
            self.c_Emit(f"{severity.name}{who} {message}{extra}")
            if exc is not None:
                tail = traceback.format_exception_only(type(exc), exc)
                self.c_Emit("".join(tail).strip())
            return True
        except Exception:
            return False
        finally:
            pass

    def m_drain_events(self) -> int:
        """Print the real-time events collected during the render; return lines printed."""
        try:
            printed = 0
            names = DspLog.s_GetComponents()
            drained = DspLog.s_GetEventRing().m_drain(self.DRAIN_BATCH)
            for code, slot, first_value, second_value, _t_ns in drained:
                is_exception = code == DspEventCode.NODE_EXCEPTION and second_value >= 0
                exc_slot = int(second_value) if is_exception else -1
                exc_obj = DspLog.s_GetObjectRing().m_take(exc_slot) if is_exception else None
                severity, template = DspEventCatalog.s_Get(code)
                if not self.m_is_enabled(severity):
                    continue
                text = template.format(
                    first_value=first_value, second_value=second_value, code=code
                )
                self.c_Emit(f"{severity.name} {names.m_get_name(slot)}: {text}")
                if isinstance(exc_obj, BaseException):
                    tail = traceback.format_exception_only(type(exc_obj), exc_obj)
                    self.c_Emit("".join(tail).strip())
                printed += 1
            return printed
        except Exception:
            return 0
        finally:
            pass
