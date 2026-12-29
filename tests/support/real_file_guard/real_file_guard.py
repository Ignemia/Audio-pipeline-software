"""Notices when a test run touched the user's own files, and puts small ones back."""

import os
from pathlib import Path


class RealFileGuard:
    """Compares files by size and time with how they were when the guard was made."""

    def __init__(self, restored: list[Path], watched_dir: Path) -> None:
        """Keep the content of `restored` and the size and time of every file in watched_dir."""
        try:
            self.__m_contents: dict[Path, bytes | None] = {
                path: path.read_bytes() if path.is_file() else None for path in restored
            }
            self.__m_watched_dir: Path = watched_dir
            self.__m_states: dict[Path, tuple[int, int]] = self.__m_read_states()
        except Exception as exc:
            raise RuntimeError(f"Real files could not be read: {exc}") from exc
        finally:
            pass

    def __m_read_states(self) -> dict[Path, tuple[int, int]]:
        """Return size and time of every guarded file that is there now."""
        try:
            paths = [*self.__m_contents, *self.__m_watched_dir.rglob("*")]
            found = [(path, path.stat()) for path in paths if path.is_file()]
            return {path: (state.st_size, state.st_mtime_ns) for path, state in found}
        except Exception:
            raise
        finally:
            pass

    def m_restore(self) -> list[Path]:
        """Return the files that changed; those with a kept content are as before again.

        A new file is only named: the guard cannot tell who made it, and it may be a model that
        the user's own app has just downloaded. A file in the watched folder is only named too:
        it is the user's own and too large to keep.
        """
        changed: list[Path] = []
        try:
            now = self.__m_read_states()
            changed = sorted(
                path
                for path in now.keys() | self.__m_states.keys()
                if now.get(path) != self.__m_states.get(path)
            )
            for path in changed:
                content = self.__m_contents.get(path)
                if content is None:
                    continue
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
                os.utime(path, ns=(self.__m_states[path][1],) * 2)
            return changed
        except Exception as exc:
            raise RuntimeError(f"Changed files {changed} could not be restored: {exc}") from exc
        finally:
            pass
