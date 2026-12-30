"""Reads what the runtime log has written to its files."""

from pathlib import Path


class RunLogText:
    """The text of the log files in one folder; call RuntimeLog.s_Flush() before reading."""

    FILE_PATTERN: str = "run-*.log*"

    @classmethod
    def s_Read(cls, logs: Path, may_be_missing: bool = False) -> str:
        """Return the text of all log files; fail when there is none.

        Otherwise a check that something is not logged would pass on an empty text by mistake.
        The first entry creates the file: with may_be_missing, no file gives an empty text.
        """
        try:
            files = sorted(logs.glob(cls.FILE_PATTERN))
            assert files or may_be_missing, f"no log file in {logs}"
            return "".join(file.read_text(encoding="utf-8") for file in files)
        except Exception:
            raise
        finally:
            pass
