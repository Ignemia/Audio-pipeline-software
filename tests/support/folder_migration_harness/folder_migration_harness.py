"""Folders on disk and file system faults for the settings folder migration tests."""

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.common import AtomicFileWriter


class FolderMigrationHarness:
    """Builds settings folders and makes reading, listing, writing or removing fail."""

    @staticmethod
    def s_WriteFiles(folder: Path, files: dict[str, bytes]) -> Path:
        """Create the folder with these files."""
        try:
            folder.mkdir(parents=True)
            for name, payload in files.items():
                (folder / name).write_bytes(payload)
            return folder
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_ReadFiles(folder: Path) -> dict[str, bytes]:
        """Return every file of the folder."""
        try:
            return {path.name: path.read_bytes() for path in folder.iterdir() if path.is_file()}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_DenyReading(patch: pytest.MonkeyPatch, denied: Path) -> bool:
        """Make the path and everything below it unreadable, as the operating system would.

        stat and lstat raise; os.path.isfile, which Path.is_file uses from Python 3.14 on,
        answers False.
        """
        try:
            read_stat = Path.stat
            read_lstat = Path.lstat
            is_file = os.path.isfile

            def Stat(path: Path, *, follow_symlinks: bool = True) -> os.stat_result:
                """Raise PermissionError for paths under denied; delegate all others."""
                if path.is_relative_to(denied):
                    raise PermissionError(f"Access is denied: {path}")
                return read_stat(path, follow_symlinks=follow_symlinks)

            def Lstat(path: Path) -> os.stat_result:
                """Raise PermissionError for paths under denied; delegate all others."""
                if path.is_relative_to(denied):
                    raise PermissionError(f"Access is denied: {path}")
                return read_lstat(path)

            def Is_File(path: str | Path) -> bool:
                """Return False for paths under denied; delegate all others."""
                return not Path(path).is_relative_to(denied) and is_file(path)

            patch.setattr(Path, "stat", Stat)
            patch.setattr(Path, "lstat", Lstat)
            patch.setattr(os.path, "isfile", Is_File)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_DenyPathCall(patch: pytest.MonkeyPatch, method_name: str, denied: Path) -> bool:
        """Make one Path method raise for this path, once the folder holding it exists."""
        try:
            call = getattr(Path, method_name)

            def Deny(path: Path) -> object:
                """Raise PermissionError for the denied path; delegate all others."""
                if path == denied and denied.parent.exists():
                    raise PermissionError(f"Access is denied: {path}")
                return call(path)

            patch.setattr(Path, method_name, Deny)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FakeLstat(patch: pytest.MonkeyPatch, faked: Path, mode: int, size: int) -> bool:
        """Report this mode and size for one path, and the real lstat for every other."""
        try:
            read_lstat = Path.lstat

            def Lstat(path: Path) -> object:
                """Answer the faked values for the faked path."""
                if path == faked:
                    return SimpleNamespace(st_mode=mode, st_size=size)
                return read_lstat(path)

            patch.setattr(Path, "lstat", Lstat)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FailWritingFile(patch: pytest.MonkeyPatch, file_name: str, reason: str) -> bool:
        """Make every write of the file with this name raise OSError."""
        try:
            write = AtomicFileWriter.s_Write

            def Fail_On_Name(target: Path, payload: bytes, temp: Path | None = None) -> bool:
                """Fail for the named file; delegate all others."""
                if target.name == file_name:
                    raise OSError(reason)
                return write(target, payload, temp)

            patch.setattr(AtomicFileWriter, "s_Write", staticmethod(Fail_On_Name))
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FailNthWrite(patch: pytest.MonkeyPatch, number: int, reason: str) -> bool:
        """Make the write call with this number, counted from 1, raise OSError."""
        try:
            write = AtomicFileWriter.s_Write
            written: list[str] = []

            def Fail_Once(target: Path, payload: bytes, temp: Path | None = None) -> bool:
                """Fail on the chosen call; delegate all others."""
                written.append(target.name)
                if len(written) == number:
                    raise OSError(reason)
                return write(target, payload, temp)

            patch.setattr(AtomicFileWriter, "s_Write", staticmethod(Fail_Once))
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_RefuseRemove(patch: pytest.MonkeyPatch) -> bool:
        """Make every removal by the atomic writer report that it failed."""
        try:

            def Refuse(target_path: Path) -> bool:
                """Report a failed removal and leave the file."""
                _ = target_path
                return False

            patch.setattr(AtomicFileWriter, "s_Remove", staticmethod(Refuse))
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_RecordWriteTemps(patch: pytest.MonkeyPatch) -> list[Path | None]:
        """Return the list that receives the staging path of every later write."""
        try:
            write = AtomicFileWriter.s_Write
            seen_temps: list[Path | None] = []

            def Record(target: Path, payload: bytes, temp: Path | None = None) -> bool:
                """Note the staging path, then write."""
                seen_temps.append(temp)
                return write(target, payload, temp)

            patch.setattr(AtomicFileWriter, "s_Write", staticmethod(Record))
            return seen_temps
        except Exception:
            raise
        finally:
            pass
