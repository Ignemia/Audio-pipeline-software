"""Unit tests for RuntimeLogFileWriter (lazy file creation and size rotation)."""

from pathlib import Path

from src.diagnostics import RuntimeLogFileWriter


class TestRuntimeLogFileWriter:
    """T-4003-24: no file before the first batch; rotation keeps at most 5 parts."""

    def test_lazy_create_and_rotation(self, tmp_path: Path) -> None:
        """Nothing is created until the first non-empty batch; rotation caps parts and size."""
        try:
            logs = tmp_path / "logs"
            writer = RuntimeLogFileWriter(max_bytes=4096, backup_count=4)
            assert writer.m_configure(logs, "20261210-120000")
            assert not logs.exists()
            assert writer.m_get_path() is None
            assert writer.m_write_batch("").m_is_ok()
            assert not logs.exists()
            entry = "2026-12-10 12:00:00.000+0100 INFO     [t] GENERAL m:1 f - " + "x" * 400 + "\n"
            for _ in range(60):
                assert writer.m_write_batch(entry * 3).m_is_ok()
            files = sorted(p.name for p in logs.iterdir())
            assert len(files) <= 5
            assert files[0] == "run-20261210-120000.log"
            for p in logs.iterdir():
                assert p.stat().st_size <= 4096
            current = writer.m_get_path()
            assert current is not None and current.name == "run-20261210-120000.log"
        except Exception:
            raise
        finally:
            pass

    def test_unwritable_directory_returns_error(self, tmp_path: Path) -> None:
        """A logs directory below a regular file yields an ERROR result."""
        try:
            blocker = tmp_path / "file.txt"
            blocker.write_text("x", encoding="utf-8")
            writer = RuntimeLogFileWriter(max_bytes=4096, backup_count=4)
            assert writer.m_configure(blocker / "logs", "s")
            assert writer.m_write_batch("line\n").m_is_err()
        except Exception:
            raise
        finally:
            pass
