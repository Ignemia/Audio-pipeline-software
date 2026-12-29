"""Unit tests for RuntimeLogFormatter (standard logging text layout)."""

import re
from unittest.mock import MagicMock

from src.diagnostics import (
    RuntimeEventCategory,
    RuntimeLogBuffer,
    RuntimeLogFormatter,
)
from src.dsp_core import DspLogSeverity

LINE = re.compile(
    r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}[+-]\d{4} (DEBUG|INFO|WARNING|ERROR|CRITICAL) *"
    r" \[[^\]]+\] [A-Z]+ \S+ \S+ - .*$"
)


class TestRuntimeLogFormatter:
    """Layout: time.ms LEVEL [thread] CATEGORY location - message | fields, stacks indented."""

    def test_record_layout_fields_and_stack(self) -> None:
        """One header line per record, key=value fields, newlines escaped, stack indented."""
        try:
            buf = RuntimeLogBuffer()
            buf.m_append(
                DspLogSeverity.ERROR,
                RuntimeEventCategory.NODE,
                "http-7",
                "src.api.x:12 do_it",
                "boom\nsecond",
                {"node": "gate", "count": 3},
                ('  File "a.py", line 1, in f\n    x = 1\n',),
            )
            text = RuntimeLogFormatter.s_FormatBatch(buf.m_begin_drain())
            lines = text.rstrip("\n").split("\n")
            assert LINE.match(lines[0])
            assert " ERROR    [http-7] NODE src.api.x:12 do_it - boom\\nsecond" in lines[0]
            assert lines[0].endswith("| node='gate' count=3")
            assert lines[1] == '      File "a.py", line 1, in f'
            assert lines[2] == "        x = 1"
            assert text.endswith("\n")
        except Exception:
            raise
        finally:
            pass

    def test_a_field_that_cannot_be_rendered_is_left_out(self) -> None:
        """The entry is written with its other fields instead of disappearing."""
        try:
            unprintable = MagicMock()
            unprintable.__repr__ = MagicMock(side_effect=RuntimeError("no text form"))
            buf = RuntimeLogBuffer()
            buf.m_append(
                DspLogSeverity.ERROR,
                RuntimeEventCategory.NODE,
                "t",
                "m:1 f",
                "boom",
                {"bad": unprintable, "count": 3},
                (),
            )
            text = RuntimeLogFormatter.s_FormatBatch(buf.m_begin_drain())
            assert text.rstrip("\n").endswith("boom | count=3")
        except Exception:
            raise
        finally:
            pass

    def test_long_field_values_are_truncated(self) -> None:
        """Field values longer than FIELD_MAX_CHARS are cut so entries stay bounded."""
        try:
            buf = RuntimeLogBuffer()
            buf.m_append(
                DspLogSeverity.INFO,
                RuntimeEventCategory.API,
                "t",
                "m:1 f",
                "m",
                {"big": "y" * 9000},
                (),
            )
            text = RuntimeLogFormatter.s_FormatBatch(buf.m_begin_drain())
            assert len(text) < 5000
            assert "..." in text
        except Exception:
            raise
        finally:
            pass
