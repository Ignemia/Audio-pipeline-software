"""Tells whether a file is there."""

import stat
from pathlib import Path


class SettingsFileProbe:
    """Says False only for a file that is not there; one that cannot be checked raises OSError.

    From Python 3.14 on, Path.is_file answers False for both.
    """

    @staticmethod
    def s_IsPlainFile(path: Path) -> bool:
        """Return True for a regular file; links are not followed."""
        try:
            return stat.S_ISREG(path.lstat().st_mode)
        except (FileNotFoundError, NotADirectoryError):
            return False
        finally:
            pass

    @staticmethod
    def s_IsFile(path: Path) -> bool:
        """Return True for a regular file or a link to one."""
        try:
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                mode = path.stat().st_mode
            return stat.S_ISREG(mode)
        except (FileNotFoundError, NotADirectoryError):
            return False
        finally:
            pass
