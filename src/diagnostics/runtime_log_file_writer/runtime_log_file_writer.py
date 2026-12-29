"""Appends formatted batches to run-<stamp>.log, creating the file lazily and rotating by size."""

import contextlib
import os
import re
from pathlib import Path

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.dsp_core import ServiceResult, StatusCode


class RuntimeLogFileWriter:
    """A clean run that never logs creates neither the directory nor the file."""

    ASIDE_SUFFIX: str = ".rotating"
    __RE_ENTRY_START: re.Pattern[str] = re.compile(r"(?<=\n)(?=\S)")

    def __init__(
        self,
        logs_dir: Path,
        run_stamp: str,
        max_bytes: int = DiagnosticsConstants.LOG_MAX_BYTES,
        backup_count: int = DiagnosticsConstants.LOG_BACKUP_COUNT,
    ) -> None:
        """Name run-<stamp>.log in logs_dir, with its size cap and the rotated parts to keep.

        Touches no filesystem: folder and file come with the first batch.
        """
        try:
            self.__m_max_bytes: int = max(1024, max_bytes)
            self.__m_backup_count: int = max(0, backup_count)
            self.__m_dir: Path = logs_dir
            self.__m_path: Path = logs_dir / f"run-{run_stamp}.log"
            self.__m_written: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_get_planned_path(self) -> Path:
        """Return the path the log will use (it may not exist yet)."""
        try:
            return self.__m_path
        except Exception as exc:
            raise RuntimeError(f"Runtime log path unavailable: {exc}") from exc
        finally:
            pass

    def m_get_path(self) -> Path | None:
        """Return the current log file, or None before the first successful write."""
        try:
            return self.__m_path if self.__m_written else None
        except Exception:
            return None
        finally:
            pass

    def __m_rotate(self, path: Path) -> bool:
        """Shift run.log -> run.log.1 -> ... and drop the oldest part; False changes no name.

        Windows refuses to move a file that somebody reads just now. The current file is moved
        first, so the other parts are touched only when it can go.
        """
        moved: list[tuple[Path, Path]] = []
        try:
            if self.__m_backup_count == 0:
                path.unlink(missing_ok=True)
                return True
            aside = path.with_name(f"{path.name}{self.ASIDE_SUFFIX}")
            path.replace(aside)
            moved.append((path, aside))
            parts = [
                path.with_name(f"{path.name}.{number}")
                for number in range(1, self.__m_backup_count + 1)
            ]
            free = next((place for place, part in enumerate(parts) if not part.exists()), None)
            last = len(parts) - 1 if free is None else free
            for place in range(last, 0, -1):
                parts[place - 1].replace(parts[place])
                moved.append((parts[place - 1], parts[place]))
            aside.replace(parts[0])
            return True
        except Exception:
            self.c_MoveBack(moved)
            return False
        finally:
            pass

    @staticmethod
    def c_MoveBack(moved: list[tuple[Path, Path]]) -> bool:
        """Undo the moves of a rotation that did not come to its end."""
        try:
            for before, after in reversed(moved):
                with contextlib.suppress(OSError):
                    after.replace(before)
            return all(before.exists() for before, _after in moved)
        except OSError:
            return False
        finally:
            pass

    def m_write_batch(self, text: str) -> ServiceResult[int]:
        """Append the batch (entry-aligned rotation), flush and fsync.

        When the file cannot be moved, the batch goes on in it and the next batch tries again.
        The result's data is the number of entries now on disk, also when a later part of the
        batch failed: those must not be written again.
        """
        written = 0
        try:
            path = self.__m_path
            if not text:
                return ServiceResult.s_Ok(0)
            self.__m_dir.mkdir(parents=True, exist_ok=True)
            size = path.stat().st_size if path.exists() else 0
            pending: list[bytes] = []
            can_rotate = True
            for entry in self.__RE_ENTRY_START.split(text):
                data = entry.encode("utf-8", errors="replace")
                if can_rotate and size > 0 and size + len(data) > self.__m_max_bytes:
                    written += self.__m_flush_pending(path, pending)
                    pending = []
                    can_rotate = self.__m_rotate(path)
                    size = 0
                pending.append(data)
                size += len(data)
            written += self.__m_flush_pending(path, pending)
            return ServiceResult.s_Ok(written)
        except OSError as exc:
            return ServiceResult.s_Err(
                f"Runtime log write failed: {exc}", StatusCode.ERROR, written
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Runtime log write failed: {exc}", data=written)
        finally:
            pass

    def __m_flush_pending(self, path: Path, pending: list[bytes]) -> int:
        """Append the pending entries and fsync; return how many they were.

        A failed append is cut off again, so no torn line or half-written group stays.
        """
        try:
            if not pending:
                return 0
            size_before = path.stat().st_size if path.exists() else 0
            try:
                with path.open("ab") as handle:
                    handle.write(b"".join(pending))
                    handle.flush()
                    os.fsync(handle.fileno())
            except OSError:
                if path.exists():
                    os.truncate(path, size_before)
                raise
            self.__m_written = True
            return len(pending)
        except OSError as exc:
            raise OSError(f"cannot append runtime log {path}: {exc}") from exc
        finally:
            pass
