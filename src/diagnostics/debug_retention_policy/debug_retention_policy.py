"""Limits the debug folders: a byte cap for the captures, a number of runs for the rest."""

import contextlib
import re
import shutil
from pathlib import Path

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.dsp_core import ServiceResult


class DebugRetentionPolicy:
    """Oldest first (names start with a UTC timestamp); never what is being written."""

    __RE_RUN_FILE: re.Pattern[str] = re.compile(DiagnosticsConstants.RUN_FILE_PATTERN)

    @staticmethod
    def c_DirSize(folder: Path) -> int:
        """Return the total size in bytes of the files below a directory."""
        try:
            return sum(entry.stat().st_size for entry in folder.rglob("*") if entry.is_file())
        except OSError:
            return 0
        finally:
            pass

    @staticmethod
    def s_Enforce(samples_dir: Path, max_bytes: int, keep_id: str | None) -> ServiceResult[int]:
        """Delete oldest captures until the total is within max_bytes; return bytes freed."""
        try:
            if not samples_dir.is_dir():
                return ServiceResult.s_Ok(0)
            captures = sorted(entry for entry in samples_dir.iterdir() if entry.is_dir())
            sizes = {folder: DebugRetentionPolicy.c_DirSize(folder) for folder in captures}
            total = sum(sizes.values())
            freed = 0
            for folder in captures:
                if total <= max_bytes:
                    break
                if keep_id is not None and folder.name == keep_id:
                    continue
                shutil.rmtree(folder, ignore_errors=True)
                gone = sizes[folder] - DebugRetentionPolicy.c_DirSize(folder)
                total -= gone
                freed += gone
            return ServiceResult.s_Ok(freed)
        except Exception as exc:
            return ServiceResult.s_Err(f"Retention enforcement failed: {exc}")
        finally:
            pass

    @staticmethod
    def s_KeepNewestRuns(folder: Path, keep_runs: int) -> ServiceResult[int]:
        """Delete the files of older runs; return how many runs were removed.

        A run is every file with its time stamp, such as all parts of one log. Files with other
        names are left alone, and so is a file that another program holds open.
        """
        try:
            if not folder.is_dir():
                return ServiceResult.s_Ok(0)
            runs: dict[str, list[Path]] = {}
            for path in folder.iterdir():
                match = DebugRetentionPolicy.__RE_RUN_FILE.match(path.name)
                if match is not None and path.is_file():
                    runs.setdefault(match.group(1), []).append(path)
            old_stamps = sorted(runs, reverse=True)[max(1, keep_runs) :]
            for stamp in old_stamps:
                for path in runs[stamp]:
                    with contextlib.suppress(OSError):
                        path.unlink()
            return ServiceResult.s_Ok(len(old_stamps))
        except Exception as exc:
            return ServiceResult.s_Err(f"Old debug files could not be removed: {exc}")
        finally:
            pass
