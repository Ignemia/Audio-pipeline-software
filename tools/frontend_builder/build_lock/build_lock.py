"""One build at a time in one checkout."""

import sys
import time
from pathlib import Path
from types import TracebackType
from typing import IO

from tools.frontend_builder.builder_constants import BuilderConstants

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl


class BuildLock:
    """A lock of the operating system: it ends with the process, also after a crash."""

    def __init__(self, path: Path, wait_s: float = BuilderConstants.LOCK_WAIT_S) -> None:
        """path is an empty file that stays; wait_s is how long another build may take."""
        try:
            self.__m_path: Path = path
            self.__m_wait_s: float = wait_s
            self.__m_file: IO[bytes] | None = None
        except Exception as exc:
            raise RuntimeError(f"No build lock: {exc}") from exc
        finally:
            pass

    def __enter__(self) -> "BuildLock":
        """Wait until no other build runs."""
        handle: IO[bytes] | None = None
        try:
            self.__m_path.parent.mkdir(parents=True, exist_ok=True)
            handle = self.__m_path.open("ab")
            deadline = time.monotonic() + self.__m_wait_s
            is_announced = False
            while not self.c_TryLock(handle):
                if not is_announced:
                    print(BuilderConstants.MSG_WAITING, flush=True)
                    is_announced = True
                if time.monotonic() > deadline:
                    raise RuntimeError(BuilderConstants.MSG_LOCK_TIMEOUT)
                time.sleep(BuilderConstants.LOCK_POLL_S)
            self.__m_file = handle
            return self
        except OSError as exc:
            raise RuntimeError(f"The build lock cannot be opened: {exc}") from exc
        finally:
            if self.__m_file is None and handle is not None:
                handle.close()

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> bool:
        """Let the next build start; an error goes on to the caller."""
        try:
            if self.__m_file is not None:
                self.c_Unlock(self.__m_file)
            return False
        except OSError:
            return False  # closing the file ends the lock too
        finally:
            if self.__m_file is not None:
                self.__m_file.close()
                self.__m_file = None

    @staticmethod
    def c_TryLock(handle: IO[bytes]) -> bool:
        """Take the lock if it is free."""
        try:
            if sys.platform == "win32":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False
        finally:
            pass

    @staticmethod
    def c_Unlock(handle: IO[bytes]) -> bool:
        """Give the lock back."""
        try:
            if sys.platform == "win32":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)
            return True
        except OSError:
            raise
        finally:
            pass
