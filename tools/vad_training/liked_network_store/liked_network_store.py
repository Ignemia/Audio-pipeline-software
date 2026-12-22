"""Remembers which networks the user likes, for each NEAT runner."""

import pickle
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.liked_network import LikedNetwork


class LikedNetworkStore:
    """A like stays in <runs>/liked/<runner> until it is taken back.

    The runner gets it at once when it trains, and again at every start, also in later rounds;
    the trainer ignores one it already has. Pickles are our own files.
    """

    FOLDER: str = "liked"
    LIVE: tuple[str, ...] = ("running", "paused")

    def __init__(self, root: Path) -> None:
        """Bind the folder with all runs."""
        try:
            self.__m_folder: Path = Path(root) / self.FOLDER
        except Exception as exc:
            raise RuntimeError("Failed to initialize LikedNetworkStore") from exc
        finally:
            pass

    def m_like(self, row: dict[str, Any], liked: LikedNetwork) -> bool:
        """Keep the like for this runner; True when it trains now and takes it over."""
        try:
            path = self.__m_folder / row["name"] / f"{liked.m_mark}.pkl"
            path.parent.mkdir(parents=True, exist_ok=True)
            partial = path.with_suffix(".tmp")
            partial.write_bytes(pickle.dumps(liked))
            partial.replace(path)
            return self.__m_tell(row, EvolutionRunFolder.LIKE, liked)
        except OSError:
            raise
        finally:
            pass

    def m_forget(self, row: dict[str, Any], mark: str = "") -> int:
        """Take back one like of this runner, or all of them; returns how many."""
        try:
            files = list((self.__m_folder / row["name"]).glob(f"{mark or '*'}.pkl"))
            for path in files:
                path.unlink(missing_ok=True)
                self.__m_tell(row, EvolutionRunFolder.FORGET, path.stem)
            return len(files)
        except OSError:
            raise
        finally:
            pass

    def m_marks(self, name: str) -> list[str]:
        """Return the marks of the networks liked for a runner."""
        try:
            return sorted(path.stem for path in (self.__m_folder / name).glob("*.pkl"))
        except OSError:
            return []
        finally:
            pass

    def m_deliver(self, name: str, folder: Path) -> int:
        """Hand every like to a runner that is about to start; returns how many."""
        try:
            link, count = EvolutionRunFolder(folder), 0
            for path in sorted((self.__m_folder / name).glob("*.pkl")):
                count += int(link.m_send_command(link.LIKE, pickle.loads(path.read_bytes())))
            return count
        except Exception as exc:
            print(f"liked networks for {name} were not delivered: {exc}", flush=True)
            return 0
        finally:
            pass

    def __m_tell(self, row: dict[str, Any], command: str, payload: Any) -> bool:
        """Send a command to the runner if it is training."""
        try:
            if row["state"] not in self.LIVE:
                return False
            return EvolutionRunFolder(Path(row["folder"])).m_send_command(command, payload)
        except Exception:
            raise
        finally:
            pass
