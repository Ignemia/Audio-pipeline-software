"""Keeps the samples directory under a byte cap by deleting whole capture directories."""

import shutil
from pathlib import Path

from src.dsp_core import ServiceResult


class DebugRetentionPolicy:
    """Oldest capture directory first (names start with a UTC timestamp); never the active one."""

    @staticmethod
    def c_DirSize(folder: Path) -> int:
        """Return the total size in bytes of the files below a directory."""
        try:
            return sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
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
            captures = sorted(p for p in samples_dir.iterdir() if p.is_dir())
            sizes = {p: DebugRetentionPolicy.c_DirSize(p) for p in captures}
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
