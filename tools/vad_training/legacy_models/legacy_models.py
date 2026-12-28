"""Where the specialists' networks go when the user starts over."""

import time
from pathlib import Path

from tools.app_log import AppLog


class LegacyModels:
    """Lives in <runs>/specialists/legacy, a numbered folder for every time.

    Nothing reads what lies there: it is not shown, and no training starts or breeds from it.
    Nothing is deleted either. Programs keep their numbers, new ones count on, so a folder that
    is moved back by hand is shown again.
    """

    FOLDER: str = "legacy"
    ARCHIVE: str = "archive"  # the best networks of all rounds, see WinnerArchive
    LIKED: str = "favourites"  # what the user likes, see FavouriteNetworks
    TRAITS: str = "traits"  # what each sound has learned about its networks, see TraitStore
    ROUND: str = "round"
    TRIES: int = 5  # a file that is being read cannot be moved on Windows
    WAIT_SECONDS: float = 0.2

    def __init__(self, root: Path) -> None:
        """Bind the specialists' folder."""
        try:
            self.__m_root: Path = Path(root)
        except TypeError as exc:
            raise RuntimeError("Failed to initialize LegacyModels") from exc
        finally:
            pass

    def m_shown(self) -> list[Path]:
        """Return the folders with networks that are in use now, not programs that never began."""
        try:
            rounds = [path for path in self.__m_root.glob(f"{self.ROUND}*")
                      if path.is_dir() and path.name.removeprefix(self.ROUND).isdigit()
                      and any(part.is_dir() for part in path.iterdir())]
            more = [self.__m_root / name for name in (self.ARCHIVE, self.LIKED, self.TRAITS)]
            return [*sorted(rounds), *(path for path in more if path.is_dir())]
        except OSError as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def m_of(self, column: str) -> list[Path]:
        """Return everything in use of one network: its folder in every round, its favourites and
        its archive.
        """
        try:
            return sorted([
                *(path / column for path in self.m_shown() if (path / column).is_dir()),
                *(self.__m_root / self.ARCHIVE).glob(f"{column}.*"),
                *(self.__m_root / self.TRAITS).glob(f"{column}.json")])
        except OSError as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def m_put_away(self) -> int:
        """Move all of them; returns how many."""
        try:
            return self.m_move(self.m_shown())
        except Exception:
            raise
        finally:
            pass

    def m_move(self, shown: list[Path]) -> int:
        """Move these files and folders; returns how many. When one cannot be moved, all stay."""
        moved: list[tuple[Path, Path]] = []
        try:
            if not shown:
                return 0
            home = self.__m_root / self.FOLDER
            numbers = [int(path.name) for path in home.glob("*") if path.name.isdigit()]
            target = home / str(max(numbers, default=0) + 1)
            target.mkdir(parents=True)
            for path in shown:
                there = target / path.relative_to(self.__m_root)
                there.parent.mkdir(parents=True, exist_ok=True)
                self.__m_move(path, there)
                moved.append((path, there))
            return len(moved)
        except OSError as exc:
            for path, there in reversed(moved):
                self.__m_move(there, path)
            raise ValueError(f"the old models could not be put away: {exc}") from exc
        finally:
            pass

    def __m_move(self, path: Path, target: Path) -> bool:
        """Move a folder; a file in it that is read just now gets a moment."""
        try:
            for left in reversed(range(self.TRIES)):
                try:
                    path.rename(target)
                    return True
                except PermissionError:
                    if not left:
                        raise
                    time.sleep(self.WAIT_SECONDS)
            return False
        except OSError:
            raise
        finally:
            pass
