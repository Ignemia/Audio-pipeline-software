"""Appends formatted batches to run-<stamp>.log, creating the file lazily and rotating by size."""

import os
import re
from pathlib import Path

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.dsp_core import ServiceResult, StatusCode


class RuntimeLogFileWriter:
    """A clean run that never logs creates neither the directory nor the file."""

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
        """Shift run.log -> run.log.1 -> ... and drop the oldest part."""
        try:
            if self.__m_backup_count == 0:
                path.unlink(missing_ok=True)
                return True
            for i in range(self.__m_backup_count, 0, -1):
                src = path if i == 1 else path.with_name(f"{path.name}.{i - 1}")
                dst = path.with_name(f"{path.name}.{i}")
                if src.exists():
                    dst.unlink(missing_ok=True)
                    src.rename(dst)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_write_batch(self, text: str) -> ServiceResult[int]:
        """Append the batch (entry-aligned rotation), flush and fsync.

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
            for entry in self.__RE_ENTRY_START.split(text):
                data = entry.encode("utf-8", errors="replace")
                if size > 0 and size + len(data) > self.__m_max_bytes:
                    written += self.__m_flush_pending(path, pending)
                    pending = []
                    self.__m_rotate(path)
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
