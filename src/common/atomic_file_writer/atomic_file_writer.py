"""Write a file completely or not at all."""

import os
import tempfile
import time
from pathlib import Path


class AtomicFileWriter:
    """The new content goes to a file beside the target, which then replaces it in one step."""

    TEMP_PREFIX: str = ".writing-"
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

        temp names the file beside the target; without it the name is unique.
        """
        staging = temp
        written: bool = False
        try:
            path = Path(target)
            path.parent.mkdir(parents=True, exist_ok=True)
            if staging is None:
                number, name = tempfile.mkstemp(
                    prefix=AtomicFileWriter.TEMP_PREFIX, dir=str(path.parent)
                )
                os.close(number)
                staging = Path(name)
            with staging.open("wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            written = AtomicFileWriter.s_Replace(staging, path)
            return written
        except OSError:
            raise
        finally:
            if not written and staging is not None:
                AtomicFileWriter.s_Remove(staging)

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
