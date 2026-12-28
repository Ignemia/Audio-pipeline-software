"""Keeps hand-made networks: saved designs, the unsaved draft, and those waiting for a runner."""

import itertools
import os
import pickle
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.training_settings import TrainingSettings


class DesignStore:
    """A design is a dict: genome, original, origin (text), folder (of its run), places, when.

    Designs live in <runs>/designs. Earlier versions kept only the network, in the run's own
    folder; those are listed too. Pickles are our own files.
    """

    FOLDER: str = "designs"
    DRAFT: str = "draft.pkl"
    WAITING: str = "waiting"
    DELIVERED: str = "inserted"  # in the run's own folder
    HISTORY: str = "history.jsonl"
    LIVE: tuple[str, ...] = ("running", "paused")
    SAVED: Iterator[int] = itertools.count()  # files that this program has named

    def __init__(self, root: Path) -> None:
        """Bind the folder with all runs."""
        try:
            self.__m_root: Path = Path(root)
            self.__m_folder: Path = self.__m_root / self.FOLDER
            self.__m_titles: dict[str, tuple[float, str]] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize DesignStore") from exc
        finally:
            pass

    @staticmethod
    def s_Name() -> str:
        """Return a new file name that sorts by time.

        The clock of Windows ticks only every 16 ms, so what is saved in one tick is counted.
        """
        try:
            return f"{time.time_ns():020d}-{next(DesignStore.SAVED):06d}-{os.getpid()}.pkl"
        except Exception:
            raise
        finally:
            pass

    def __m_write(self, path: Path, value: Any) -> bool:
        """Write a file whole."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            EvolutionRunFolder.s_Write(path, pickle.dumps(value))
            return True
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_save(
        self, genome: Any, original: Any, origin: str, folder: str,
        places: dict[int, tuple[float, float]] | None = None,
    ) -> bool:
        """Add a design to the list; places are where its neurons are drawn."""
        try:
            design = {"genome": genome, "original": original, "origin": origin,
                      "folder": folder, "places": places or {}, "when": time.time()}
            return self.__m_write(self.__m_folder / self.s_Name(), design)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_save_draft(
        self, genome: Any, original: Any, origin: str, folder: str,
        places: dict[int, tuple[float, float]] | None = None,
    ) -> bool:
        """Remember the network on the drawing board, so closing the window loses nothing."""
        try:
            design = {"genome": genome, "original": original, "origin": origin,
                      "folder": folder, "places": places or {}, "when": time.time()}
            return self.__m_write(self.__m_folder / self.DRAFT, design)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_read_draft(self) -> dict[str, Any] | None:
        """Return the network that was on the drawing board last."""
        try:
            path = self.__m_folder / self.DRAFT
            return self.m_open(path) if path.is_file() else None
        except OSError as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    def m_open(self, path: Path) -> dict[str, Any] | None:
        """Return a design; None when it cannot be read."""
        try:
            path = Path(path)
            stored = pickle.loads(path.read_bytes())
            if isinstance(stored, dict):
                return stored
            run = path.parent.parent
            original = EvolutionRunFolder(run).m_read_genome()
            return {"genome": stored, "original": original or stored, "folder": str(run),
                    "origin": f"{run.name} ({run.parent.name})", "when": path.stat().st_mtime}
        except Exception as exc:
            return AppLog.s_Handled(exc, None)
        finally:
            pass

    def m_list(self) -> list[tuple[str, Path]]:
        """Return (title, file) of every saved design, newest first."""
        try:
            files = [p for p in self.__m_folder.glob("*.pkl") if p.name != self.DRAFT]
            for pattern in ("*/designs/*.pkl", "*/*/designs/*.pkl"):
                files += list(self.__m_root.glob(pattern))
            files.sort(key=lambda path: -path.stat().st_mtime)
            named = ((self.__m_title(path), path) for path in files)
            return [(title, path) for title, path in named if title]
        except OSError as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def __m_title(self, path: Path) -> str:
        """Return when a design was made, from what, and its size."""
        try:
            changed = path.stat().st_mtime
            known = self.__m_titles.get(str(path))
            if known is None or known[0] != changed:
                design, title = self.m_open(path), ""
                if design is not None:
                    size = Population_Size(design["genome"])
                    clock = time.strftime("%d.%m. %H:%M:%S", time.localtime(design["when"]))
                    title = f"{clock}  {size['neurons']} neurons, {size['links']} links"
                known = (changed, title)
                self.__m_titles[str(path)] = known
            return known[1]
        except Exception as exc:
            return AppLog.s_Handled(exc, "")
        finally:
            pass

    def m_measure(self, row: dict[str, Any]) -> tuple[int, int]:
        """Return the population and the number of batches of a NEAT runner."""
        try:
            status = row["status"]
            if row["state"] in self.LIVE and "population" in status:
                return int(status["population"]), int(status.get("batches", 1))
            plan = TrainingSettings.s_Load(self.__m_root, "neat", row["name"])
            return int(plan.m_get("population")), int(plan.m_get("batches"))
        except Exception as exc:
            return AppLog.s_Handled(exc, (1000, 1))
        finally:
            pass

    def m_send(self, row: dict[str, Any], request: ManualChildRequest) -> bool:
        """Send into a live run: True. Else it waits until that runner trains again: False."""
        try:
            if row["state"] in self.LIVE:
                link = EvolutionRunFolder(Path(row["folder"]))
                if link.m_send_command(link.CHILD, request):
                    return True
                raise OSError("The run's folder could not be written")
            path = self.__m_folder / self.WAITING / row["name"] / self.s_Name()
            if not self.__m_write(path, request):
                raise OSError("The designs folder could not be written")
            return False
        except OSError:
            raise
        finally:
            pass

    def m_count_waiting(self) -> dict[str, int]:
        """Return how many designs wait for each runner."""
        try:
            found: dict[str, int] = {}
            for path in sorted((self.__m_folder / self.WAITING).glob("*/*.pkl")):
                found[path.parent.name] = found.get(path.parent.name, 0) + 1
            return found
        except OSError as exc:
            return AppLog.s_Expected(exc, {})
        finally:
            pass

    def m_withdraw(self) -> int:
        """Take back every waiting design; the saved designs stay."""
        try:
            files = list((self.__m_folder / self.WAITING).glob("*/*.pkl"))
            for path in files:
                path.unlink(missing_ok=True)
            return len(files)
        except OSError as exc:
            return AppLog.s_Expected(exc, 0)
        finally:
            pass

    def m_deliver(self, name: str, folder: Path) -> int:
        """Hand the waiting designs to a runner that is about to start.

        The run keeps them in its folder. When it broke off before its first results were saved
        and starts again, it gets them once more.
        """
        try:
            link, count = EvolutionRunFolder(folder), 0
            kept = Path(folder) / self.DELIVERED
            lost = kept.is_dir() and not (Path(folder) / self.HISTORY).is_file()
            again = sorted(kept.glob("*.pkl")) if lost else []
            for path in again:
                count += int(link.m_send_command(link.CHILD, pickle.loads(link.s_Read(path))))
            for path in sorted((self.__m_folder / self.WAITING / name).glob("*.pkl")):
                if link.m_send_command(link.CHILD, pickle.loads(link.s_Read(path))):
                    kept.mkdir(parents=True, exist_ok=True)
                    link.s_Swap(path, kept / path.name)
                    count += 1
            return count
        except Exception as exc:
            AppLog.s_Failed(exc, f"designs for {name} were not delivered")
            return 0
        finally:
            pass
