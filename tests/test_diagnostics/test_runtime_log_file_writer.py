"""Unit tests for RuntimeLogFileWriter (lazy file creation and size rotation)."""

import os
from collections.abc import Callable
from pathlib import Path

import pytest

from src.diagnostics import RuntimeLogFileWriter


class TestRuntimeLogFileWriter:
    """T-4003-24: no file before the first batch; rotation keeps at most 5 parts."""

    def test_lazy_create_and_rotation(self, tmp_path: Path) -> None:
        """Nothing is created before the first batch; rotation moves whole entries along 5 parts."""
        try:
            logs = tmp_path / "logs"
            writer = RuntimeLogFileWriter(logs, "20261210-120000", max_bytes=4096, backup_count=4)
            assert not logs.exists()
            assert writer.m_get_path() is None
            assert writer.m_write_batch("").m_is_ok()
            assert not logs.exists()
            head = "2026-12-10 12:00:00.000+0100 INFO     [t] GENERAL m:1 f - entry "
            entries = [f"{head}{number:04d} {'x' * 400}\n" for number in range(180)]
            for first in range(0, 180, 3):
                assert writer.m_write_batch("".join(entries[first : first + 3])).m_is_ok()
            current_name = "run-20261210-120000.log"
            names = [f"{current_name}.{index}" for index in (4, 3, 2, 1)] + [current_name]
            assert sorted(p.name for p in logs.iterdir()) == sorted(names)
            kept: list[str] = []
            for name in names:  # oldest part first
                part = (logs / name).read_bytes()
                assert len(part) <= 4096 and part.startswith(head.encode("utf-8"))
                kept += part.decode("utf-8").splitlines(keepends=True)
            assert kept == entries[-len(kept) :]
            current = writer.m_get_path()
            assert current is not None and current.name == "run-20261210-120000.log"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("held", ["run-s.log", "run-s.log.1", "run-s.log.2"])
    def test_a_part_that_is_being_read_costs_no_other_part(
        self, held: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Windows refuses to move an open file: all entries stay, and later it rotates again."""
        replace, rename = Path.replace, Path.rename
        readers = [held]

        def move(plain_move: Callable[[Path, Path], Path], source: Path, target: Path) -> Path:
            """Refuse to move the file that is read."""
            try:
                if source.name in readers:
                    raise PermissionError(f"{source.name} is open")
                return plain_move(source, target)
            except OSError:
                raise
            finally:
                pass

        def read_all() -> str:
            """Return the first letters of all parts, oldest first."""
            try:
                parts = sorted(tmp_path.iterdir(), reverse=True)
                lines = "".join(part.read_text(encoding="utf-8") for part in parts).splitlines()
                return "".join(line[0] for line in lines)
            except Exception:
                raise
            finally:
                pass

        try:
            writer = RuntimeLogFileWriter(tmp_path, "s", max_bytes=1024, backup_count=4)
            for letter in "abc":
                assert writer.m_write_batch(f"{letter * 700}\n").m_is_ok()
            monkeypatch.setattr(Path, "replace", lambda *files: move(replace, *files))
            monkeypatch.setattr(Path, "rename", lambda *files: move(rename, *files))
            for letter in "de":
                assert writer.m_write_batch(f"{letter * 700}\n").m_is_ok()
            assert read_all() == "abcde"
            names = ["run-s.log", "run-s.log.1", "run-s.log.2"]
            assert sorted(part.name for part in tmp_path.iterdir()) == names

            readers.clear()
            assert writer.m_write_batch(f"{'f' * 700}\n").m_is_ok()
            assert read_all() == "abcdef"
            assert (tmp_path / "run-s.log").read_text(encoding="utf-8")[0] == "f"
        except Exception:
            raise
        finally:
            pass

    def test_half_failed_batch_says_what_is_on_disk(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The second file fails to sync: one entry is written, nothing torn is left behind."""
        synced: list[int] = []

        def sync_once(_handle: int) -> bool:
            """Succeed the first time, then the disk is full."""
            try:
                if synced:
                    raise OSError("disk full")
                synced.append(_handle)
                return True
            except OSError:
                raise
            finally:
                pass

        try:
            monkeypatch.setattr(os, "fsync", sync_once)
            writer = RuntimeLogFileWriter(tmp_path, "s", max_bytes=1024, backup_count=2)
            entries = "".join(f"{letter * 700}\n" for letter in "ab")
            res = writer.m_write_batch(entries)
            assert res.m_is_err() and res.m_get_data() == 1
            assert (tmp_path / "run-s.log").read_bytes() == b""
            assert (tmp_path / "run-s.log.1").read_bytes() == b"a" * 700 + b"\n"
        except Exception:
            raise
        finally:
            pass

    def test_unwritable_directory_returns_error(self, tmp_path: Path) -> None:
        """A logs directory below a regular file yields an ERROR result."""
        try:
            blocker = tmp_path / "file.txt"
            blocker.write_text("x", encoding="utf-8")
            writer = RuntimeLogFileWriter(blocker / "logs", "s", max_bytes=4096, backup_count=4)
            assert writer.m_write_batch("line\n").m_is_err()
        except Exception:
            raise
        finally:
            pass
