"""Standard logging text layout for runtime log entries."""

import datetime
from collections.abc import Mapping, Sequence

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.runtime_log_record import RuntimeLogRecord
from src.dsp_core import DspBaseConstants


class RuntimeLogFormatter:
    """time.ms LEVEL [thread] CATEGORY location - message | key=value, stacks indented."""

    STACK_INDENT: str = "    "
    ELLIPSIS: str = "..."

    @staticmethod
    def c_Clip(text: str) -> str:
        """Cut text to FIELD_MAX_CHARS and mark the cut."""
        try:
            limit = DiagnosticsConstants.FIELD_MAX_CHARS
            if len(text) <= limit:
                return text
            return text[:limit] + RuntimeLogFormatter.ELLIPSIS
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def c_FormatFields(fields: Mapping[str, object]) -> str:
        """Return ' | key=value ...'; a value that cannot be rendered is left out."""
        try:
            pairs: list[str] = []
            for key, value in fields.items():
                try:
                    pairs.append(f"{key}={RuntimeLogFormatter.c_Clip(repr(value))}")
                except Exception:
                    continue  # the entry matters more than one of its fields
            return f" | {' '.join(pairs)}" if pairs else ""
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def c_FormatTime(wall_ns: int) -> str:
        """Return local 'YYYY-MM-DD HH:MM:SS.mmm+hhmm' (with the UTC offset) for an epoch time."""
        try:
            seconds = wall_ns // DspBaseConstants.NS_PER_SEC
            millis = (wall_ns // DspBaseConstants.NS_PER_MS) % DspBaseConstants.MS_PER_SEC
            stamp = datetime.datetime.fromtimestamp(seconds).astimezone()
            return f"{stamp:%Y-%m-%d %H:%M:%S}.{millis:03d}{stamp:%z}"
        except Exception:
            return "0000-00-00 00:00:00.000+0000"
        finally:
            pass

    @staticmethod
    def s_FormatRecord(record: RuntimeLogRecord) -> str:
        """Render one record: a header line followed by indented stack lines."""
        try:
            message = RuntimeLogFormatter.c_Clip(record.m_get_message())
            message = message.replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n")
            fields_text = RuntimeLogFormatter.c_FormatFields(record.m_get_fields())
            header = (
                f"{RuntimeLogFormatter.c_FormatTime(record.m_get_wall_ns())} "
                f"{record.m_get_severity().name:<8} [{record.m_get_thread_name()}] "
                f"{record.m_get_category().value} {record.m_get_location()} - "
                f"{message}{fields_text}"
            )
            lines = [header]
            for chunk in record.m_get_stack():
                for line in chunk.splitlines():
                    if line.strip():
                        lines.append(f"{RuntimeLogFormatter.STACK_INDENT}{line.rstrip()}")
            return "\n".join(lines)
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def s_FormatBatch(records: Sequence[RuntimeLogRecord]) -> str:
        """Render records in order, one entry per header, newline terminated."""
        try:
            rendered = [RuntimeLogFormatter.s_FormatRecord(r) for r in records]
            return "".join(f"{text}\n" for text in rendered if text)
        except Exception:
            return ""
        finally:
            pass
