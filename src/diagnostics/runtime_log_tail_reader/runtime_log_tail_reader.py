"""Reads the newest runtime log entries backwards in blocks, never the whole file."""

import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.enums import RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class RuntimeLogTailReader:
    """Entry = header line plus its indented stack lines; rotated parts are read newest first."""

    BLOCK_BYTES: int = 65536
    SCAN_MAX_ENTRIES: int = 200_000
    TIME_FORMAT: str = "%Y-%m-%d %H:%M:%S.%f%z"
    NS_PER_MS: int = 1_000_000
    MS_PER_SECOND: int = 1000
    __RE_HEADER: re.Pattern[str] = re.compile(
        r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}[+-]\d{4}) +\S+ +\[[^\]]*\] ([A-Z]+) "
    )

    @staticmethod
    def c_ParseTimestampNs(text: str) -> int:
        """Convert a log timestamp (with UTC offset, ms precision) to epoch nanoseconds."""
        try:
            stamp = datetime.strptime(text, RuntimeLogTailReader.TIME_FORMAT)
            millis = round(stamp.timestamp() * RuntimeLogTailReader.MS_PER_SECOND)
            return millis * RuntimeLogTailReader.NS_PER_MS
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def c_IterLinesBackward(path: Path) -> Iterator[str]:
        """Yield the non-empty lines of a file from the last to the first, one block at a time."""
        try:
            with path.open("rb") as handle:
                handle.seek(0, 2)
                pos = handle.tell()
                carry = b""
                while pos > 0:
                    size = min(RuntimeLogTailReader.BLOCK_BYTES, pos)
                    pos -= size
                    handle.seek(pos)
                    parts = (handle.read(size) + carry).split(b"\n")
                    carry = parts[0] if pos > 0 else b""
                    for raw in reversed(parts[1:] if pos > 0 else parts):
                        if raw.strip():
                            yield raw.decode("utf-8", errors="replace").rstrip("\r")
        except OSError:
            return
        finally:
            pass

    @staticmethod
    def c_IterEntriesBackward(paths: list[Path]) -> Iterator[str]:
        """Yield whole entries newest first across the current file and its rotated parts."""
        try:
            for path in paths:
                pending: list[str] = []
                for line in RuntimeLogTailReader.c_IterLinesBackward(path):
                    if line[:1].isspace():
                        pending.append(line)
                        continue
                    yield "\n".join([line, *reversed(pending)])
                    pending = []
        except Exception:
            return
        finally:
            pass

    @staticmethod
    def c_Parts(path: Path) -> list[Path]:
        """Return the current file followed by its rotated parts .1, .2, ... that exist."""
        try:
            parts = [path]
            index = 1
            while True:
                part = path.with_name(f"{path.name}.{index}")
                if not part.exists():
                    return parts
                parts.append(part)
                index += 1
        except Exception:
            return [path]
        finally:
            pass

    @staticmethod
    def s_ReadTail(
        path: Path, lines: int, category: RuntimeEventCategory | None = None
    ) -> ServiceResult[list[str]]:
        """Return the last N entries (oldest first), optionally of one category."""
        try:
            if not path.exists():
                return ServiceResult.s_Err(f"Log file not found: {path}", code=StatusCode.WARNING)
            wanted = max(1, min(lines, DiagnosticsConstants.TAIL_MAX_LINES))
            found: list[str] = []
            scanned = 0
            for entry in RuntimeLogTailReader.c_IterEntriesBackward(
                RuntimeLogTailReader.c_Parts(path)
            ):
                scanned += 1
                if category is not None:
                    match = RuntimeLogTailReader.__RE_HEADER.match(entry)
                    if match is None or match.group(2) != category.value:
                        continue
                found.append(entry)
                if len(found) >= wanted or scanned >= RuntimeLogTailReader.SCAN_MAX_ENTRIES:
                    break
            found.reverse()
            return ServiceResult.s_Ok(found)
        except Exception as exc:
            return ServiceResult.s_Err(f"Log tail failed: {exc}")
        finally:
            pass

    @staticmethod
    def s_ReadWindow(
        path: Path, start_wall_ns: int, end_wall_ns: int, max_lines: int
    ) -> ServiceResult[list[str]]:
        """Return entries whose timestamp lies in [start, end] (oldest first), newest-capped."""
        try:
            if not path.exists():
                return ServiceResult.s_Err(f"Log file not found: {path}", code=StatusCode.WARNING)
            found: list[str] = []
            scanned = 0
            for entry in RuntimeLogTailReader.c_IterEntriesBackward(
                RuntimeLogTailReader.c_Parts(path)
            ):
                scanned += 1
                match = RuntimeLogTailReader.__RE_HEADER.match(entry)
                if match is None:
                    continue
                stamp = RuntimeLogTailReader.c_ParseTimestampNs(match.group(1))
                if stamp < start_wall_ns:
                    break
                if stamp <= end_wall_ns:
                    found.append(entry)
                if (
                    len(found) >= max(1, max_lines)
                    or scanned >= RuntimeLogTailReader.SCAN_MAX_ENTRIES
                ):
                    break
            found.reverse()
            return ServiceResult.s_Ok(found)
        except Exception as exc:
            return ServiceResult.s_Err(f"Log window read failed: {exc}")
        finally:
            pass
