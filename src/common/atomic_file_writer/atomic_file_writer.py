"""Write a file completely or not at all."""

import os
import stat
import time
import uuid
from pathlib import Path


class AtomicFileWriter:
    """The new content goes to a file beside the target, which then replaces it in one step."""

    TEMP_PREFIX: str = ".writing-"
    LEFTOVER_AGE_S: float = 3600.0  # a younger one may still be written by another process
    REPLACE_ATTEMPTS: int = 3
    REPLACE_PAUSE_S: float = 0.02

    @staticmethod
    def s_Replace(source: Path, target: Path) -> bool:
        """Move source over target; a virus scanner may hold the target for a moment."""
        try:
            for attempt in range(1, AtomicFileWriter.REPLACE_ATTEMPTS + 1):
                try:
                    os.replace(source, target)
                    return True
                except PermissionError:
                    if attempt == AtomicFileWriter.REPLACE_ATTEMPTS:
                        raise
                    time.sleep(AtomicFileWriter.REPLACE_PAUSE_S)
            return False
        except OSError:
            raise
        finally:
            pass

    @staticmethod
    def s_Write(target: str | Path, payload: bytes, temp: Path | None = None) -> bool:
        """Create the folder and write payload; raises OSError and leaves the old file on failure.

        Whatever stops the write, also Ctrl+C or a lack of memory, the file beside the target goes.

        temp names the file beside the target; without it the name is unique. The new file gets
        the permissions of the old one, else the ones every new file of the process gets.
        """
        staging = temp
        written: bool = False
        try:
            path = Path(target)
            path.parent.mkdir(parents=True, exist_ok=True)
            if staging is None:  # not mkstemp: its files can be read by their owner only
                staging = path.parent / f"{AtomicFileWriter.TEMP_PREFIX}{uuid.uuid4().hex}"
            with staging.open("wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            AtomicFileWriter.s_KeepMode(path, staging)
            written = AtomicFileWriter.s_Replace(staging, path)
            return written
        except OSError:
            raise
        finally:
            if not written and staging is not None:
                AtomicFileWriter.s_Remove(staging)

    @staticmethod
    def s_KeepMode(target: Path, staging: Path) -> bool:
        """Linux and macOS: copy the permissions of the file that is about to be replaced."""
        try:
            if os.name == "nt" or not target.is_file():  # Windows: the folder decides
                return False
            os.chmod(staging, stat.S_IMODE(target.stat().st_mode))
            return True
        except OSError:
            return False
        finally:
            pass

    @staticmethod
    def s_RemoveLeftovers(folder: Path) -> int:
        """Delete what a process left in folder when it was ended while writing; the count."""
        try:
            newest = time.time() - AtomicFileWriter.LEFTOVER_AGE_S
            return sum(
                AtomicFileWriter.s_Remove(path)
                for path in folder.glob(f"{AtomicFileWriter.TEMP_PREFIX}*")
                if path.stat().st_mtime < newest
            )
        except OSError:
            return 0
        finally:
            pass

    @staticmethod
    def s_Remove(path: Path) -> bool:
        """Delete a leftover file if it is there."""
        try:
            path.unlink(missing_ok=True)
            return True
        except OSError:
            return False
        finally:
            pass
