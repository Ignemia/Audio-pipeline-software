"""Puts a finished build in the place of the old one."""

import os
import shutil
import time
from pathlib import Path

from tools.frontend_builder.builder_constants import BuilderConstants


class OutputSwap:
    """Only renames, so there is no moment with half a file; a failure puts the old build back."""

    def __init__(self, output: Path, backup: Path, entries: tuple[str, ...], stamp: str) -> None:
        """entries are the names the build owns in output; backup lies on the same drive."""
        try:
            self.__m_output: Path = output
            self.__m_backup: Path = backup
            # A stamp beside the entries goes last: it says that all of them belong together.
            is_inside = any(stamp.startswith(f"{entry}/") for entry in entries)
            self.__m_loose_stamp: str = "" if is_inside else stamp
            self.__m_entries: tuple[str, ...] = entries if is_inside else (*entries, stamp)
        except Exception as exc:
            raise RuntimeError(f"No output swap: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_Move(source: Path, target: Path) -> bool:
        """Rename, and try again while a program holds a file."""
        try:
            for attempt in range(1, BuilderConstants.MOVE_ATTEMPTS + 1):
                try:
                    os.replace(source, target)
                    return True
                except PermissionError:
                    if attempt == BuilderConstants.MOVE_ATTEMPTS:
                        raise
                    time.sleep(BuilderConstants.MOVE_PAUSE_S)
            return False
        except OSError:
            raise
        finally:
            pass

    @staticmethod
    def c_Delete(path: Path) -> bool:
        """Delete a file or folder if it is there; False when something of it stays."""
        try:
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
            return not path.exists()
        except OSError:
            return False
        finally:
            pass

    def m_recover(self) -> bool:
        """After a swap that was cut off, put back what is missing; True when there was one."""
        try:
            if not self.__m_backup.is_dir():
                return False
            if self.__m_loose_stamp:  # old and new entries may be mixed: build again
                self.c_Delete(self.__m_backup / self.__m_loose_stamp)
            for entry in self.__m_entries:
                kept = self.__m_backup / entry
                if kept.exists() and not (self.__m_output / entry).exists():
                    self.c_Move(kept, self.__m_output / entry)
            self.c_Delete(self.__m_backup)
            return True
        except OSError as exc:
            raise RuntimeError(f"The earlier build could not be put back: {exc}") from exc
        finally:
            pass

    def m_swap(self, staging: Path) -> bool:
        """Replace the entries of the output with those in staging."""
        moved_out: list[str] = []
        moved_in: list[str] = []
        try:
            self.__m_output.mkdir(parents=True, exist_ok=True)
            self.__m_backup.mkdir(parents=True, exist_ok=True)
            for entry in reversed(self.__m_entries):
                if (self.__m_output / entry).exists():
                    self.c_Move(self.__m_output / entry, self.__m_backup / entry)
                    moved_out.append(entry)
            for entry in self.__m_entries:
                self.c_Move(staging / entry, self.__m_output / entry)
                moved_in.append(entry)
            self.c_Delete(self.__m_backup)
            return True
        except OSError as exc:
            for entry in moved_in:
                self.c_Delete(self.__m_output / entry)
            for entry in moved_out:
                self.c_Move(self.__m_backup / entry, self.__m_output / entry)
            self.c_Delete(self.__m_backup)
            raise RuntimeError(f"The new build could not be put in place: {exc}") from exc
        finally:
            pass
