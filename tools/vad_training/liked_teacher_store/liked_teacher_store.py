"""Remembers which GRUs the user likes: they teach HYBRID, whatever their score is."""

import hashlib
import json
import shutil
import time
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore


class LikedTeacherStore:
    """A like copies the GRU to <runs>/liked/round<number>/<runner>, because a run goes on.

    It counts for the runs that start later in the same round and for the next round. While there
    are likes, one of them is the teacher of HYBRID, and every new GRU run starts from one.
    """

    FOLDER: str = "liked"
    SOURCE: str = "best_model.pt"

    def __init__(self, store: EvolutionRunStore) -> None:
        """Bind the runs."""
        try:
            self.__m_store: EvolutionRunStore = store
        except Exception as exc:
            raise RuntimeError("Failed to initialize LikedTeacherStore") from exc
        finally:
            pass

    def __m_place(self, back: int = 0) -> Path:
        """Return the folder for the current round, or for one that many rounds ago."""
        try:
            number = self.__m_store.m_get_round() - back
            return self.__m_store.m_root / self.FOLDER / f"round{number}"
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Mark(folder: Path) -> str:
        """Return a short text that is the same only for the same GRU; "" without one."""
        try:
            path = Path(folder) / LikedTeacherStore.SOURCE
            return hashlib.sha256(EvolutionRunFolder.s_Read(path)).hexdigest()[:16]
        except OSError as exc:
            return AppLog.s_Expected(exc, "")
        finally:
            pass

    @staticmethod
    def s_Stamp(path: Path) -> str:
        """Return the name of a GRU's translation: its round, its run and when it was saved."""
        try:
            return f"{path.parent.parent.name}_{path.parent.name}_{path.stat().st_mtime_ns}"
        except OSError as exc:
            raise ValueError(f"the GRU is gone: {exc}") from exc
        finally:
            pass

    def m_like(self, row: dict[str, Any]) -> str:
        """Keep a run's best GRU; returns its mark."""
        try:
            source, mark = Path(row["folder"]) / self.SOURCE, self.s_Mark(Path(row["folder"]))
            if not mark:
                raise ValueError("this run has no GRU yet")
            path = self.__m_place() / row["name"] / f"{mark}.pt"
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, path)
            note = {"name": row["name"], "rating": row["rating"] or 0.0, "when": time.time(),
                    "stamp": self.s_Stamp(source)}
            EvolutionRunFolder.s_Write(path.with_suffix(".json"), json.dumps(note).encode("utf-8"))
            return mark
        except (OSError, KeyError) as exc:
            raise ValueError(f"the GRU could not be kept: {exc}") from exc
        finally:
            pass

    def m_forget(self, name: str, mark: str = "") -> int:
        """Take back one like of this runner, or all of them; returns how many."""
        try:
            files = list((self.__m_place() / name).glob(f"{mark or '*'}.pt"))
            for path in files:
                path.with_suffix(".json").unlink(missing_ok=True)
                path.unlink(missing_ok=True)
            return len(files)
        except OSError as exc:
            return AppLog.s_Handled(exc, 0)
        finally:
            pass

    def m_marks(self, name: str) -> list[str]:
        """Return the marks of the GRUs liked for a runner in this round."""
        try:
            return sorted(path.stem for path in (self.__m_place() / name).glob("*.pt"))
        except OSError as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def m_current(self) -> list[dict[str, Any]]:
        """Return the liked GRUs that count now, the latest like first: name, file, rating, stamp.

        Likes of this round replace those of the round before.
        """
        try:
            for back in (0, 1):
                found = []
                for path in self.__m_place(back).glob("*/*.pt"):
                    note = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
                    found.append({**note, "file": str(path)})
                if found:
                    return sorted(found, key=lambda entry: -float(entry["when"]))
            return []
        except (OSError, ValueError, KeyError) as exc:
            AppLog.s_Failed(exc, "liked GRUs cannot be read")
            return []
        finally:
            pass
