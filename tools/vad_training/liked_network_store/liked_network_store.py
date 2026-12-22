"""Remembers which networks the user likes, for each round and NEAT runner."""

import pickle
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.liked_network import LikedNetwork


class LikedNetworkStore:
    """A like is kept in <runs>/liked/round<number>/<runner>, by the round in which it was given.

    The runner gets it at once when it trains, or when it starts later in the same round. In the
    next round every NEAT and HYBRID run is built from it; after that it no longer counts. Pickles
    are our own files.
    """

    FOLDER: str = "liked"
    LIVE: tuple[str, ...] = ("running", "paused")

    def __init__(self, root: Path) -> None:
        """Bind the folder with all runs."""
        try:
            self.__m_root: Path = Path(root)
        except Exception as exc:
            raise RuntimeError("Failed to initialize LikedNetworkStore") from exc
        finally:
            pass

    def __m_place(self, back: int = 0) -> Path:
        """Return the folder for the current round, or for one that many rounds ago."""
        try:
            number = EvolutionRunStore(self.__m_root).m_get_round() - back
            return self.__m_root / self.FOLDER / f"round{number}"
        except Exception:
            raise
        finally:
            pass

    def m_previous(self) -> list[tuple[str, LikedNetwork]]:
        """Return (runner, like) of the round before."""
        try:
            files = sorted(self.__m_place(1).glob("*/*.pkl"))
            return [(path.parent.name, pickle.loads(path.read_bytes())) for path in files]
        except Exception as exc:
            print(f"liked networks of the last round cannot be read: {exc}", flush=True)
            return []
        finally:
            pass

    def m_like(self, row: dict[str, Any], liked: LikedNetwork) -> bool:
        """Keep the like for this runner; True when it trains now and takes it over."""
        try:
            path = self.__m_place() / row["name"] / f"{liked.m_mark}.pkl"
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
            files = list((self.__m_place() / row["name"]).glob(f"{mark or '*'}.pkl"))
            for path in files:
                path.unlink(missing_ok=True)
                self.__m_tell(row, EvolutionRunFolder.FORGET, path.stem)
            return len(files)
        except OSError:
            raise
        finally:
            pass

    def m_marks(self, name: str) -> list[str]:
        """Return the marks of the networks liked for a runner in this round."""
        try:
            return sorted(path.stem for path in (self.__m_place() / name).glob("*.pkl"))
        except OSError:
            return []
        finally:
            pass

    def m_deliver(self, name: str, folder: Path) -> int:
        """Hand the likes of this round to a runner that is about to start; returns how many."""
        try:
            link, count = EvolutionRunFolder(folder), 0
            for path in sorted((self.__m_place() / name).glob("*.pkl")):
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
