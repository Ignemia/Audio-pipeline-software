"""Reads what training runs write, for the monitor window."""

import json
import time
from pathlib import Path
from typing import Any


class EvolutionRunStore:
    """Phases come from <root>/phases.json; each run is a folder with a history.jsonl.

    Without that file every folder under the root that has a history is shown. Reading never
    writes, so a monitor cannot disturb training.
    """

    PHASES_FILE: str = "phases.json"
    HISTORY_FILE: str = "history.jsonl"
    IDLE_SECONDS: float = 120.0
    MODEL_FILES: tuple[str, ...] = ("best_model.json", "best_model_view.json")

    def __init__(self, root: Path) -> None:
        """Bind the folder that holds the runs."""
        try:
            self.__m_root: Path = Path(root)
        except Exception as exc:
            raise RuntimeError("Failed to initialize EvolutionRunStore") from exc
        finally:
            pass

    def m_read_history(self, folder: Path) -> list[dict[str, Any]]:
        """Return the records of one run; a half-written last line is skipped."""
        try:
            records = []
            path = Path(folder) / self.HISTORY_FILE
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
            return records
        except OSError:
            return []
        finally:
            pass

    def m_read_model(self, folder: Path) -> dict[str, Any] | None:
        """Return the run's front runner as a drawable network, or None while there is none.

        The dict holds layers, links [target, source column, weight], inputs, outputs, leak (when
        the nodes have one), kind and dev_auc.
        """
        try:
            for name in self.MODEL_FILES:
                path = Path(folder) / name
                if not path.is_file():
                    continue
                document = json.loads(path.read_text(encoding="utf-8"))
                if "networks" not in document:
                    return document
                network = document["networks"]["main"]
                note = document.get("metadata", {})
                return {
                    "inputs": len(network["mean"]),
                    "outputs": int(network["outputs"]),
                    "layers": network["layers"],
                    "links": network["links"],
                    "leak": network["leak"],
                    "kind": note.get("kind", "neat"),
                    "dev_auc": float(note["dev_auc"]) if "dev_auc" in note else None,
                }
            return None
        except Exception:
            return None
        finally:
            pass

    def m_read_run(self, spec: dict[str, Any]) -> dict[str, Any]:
        """Return what the window shows for one run.

        spec holds name, folder (absolute or under the root) and generations or minutes as the
        planned end.
        """
        try:
            folder = Path(spec.get("folder", spec["name"]))
            folder = folder if folder.is_absolute() else self.__m_root / folder
            records = self.m_read_history(folder)
            row = {"name": spec["name"], "state": "waiting", "progress": 0.0, "at": "not started",
                   "best": None, "auc": None, "curve": [], "folder": str(folder)}
            if not records:
                return row
            last = records[-1]
            gradient = "step" in last
            done = int(last["step"]) if gradient else int(last["generation"]) + 1
            target = int(spec.get("steps" if gradient else "generations", 0))
            unit = "step" if gradient else "gen"
            history = folder / self.HISTORY_FILE
            idle = time.time() - history.stat().st_mtime > self.IDLE_SECONDS
            model = self.m_read_model(folder)
            auc = last.get("dev_auc") or (model or {}).get("dev_auc")
            state = "done" if idle or (target and done >= target) else "running"
            progress = min(1.0, done / target) if target else 0.0
            if not target and spec.get("minutes"):
                started = (folder / spec.get("marker", self.HISTORY_FILE)).stat().st_ctime
                progress = min(1.0, (time.time() - started) / (60.0 * spec["minutes"]))
            row.update(
                state=state,
                progress=1.0 if state == "done" else progress,
                at=f"{unit} {done} / {target}" if target else f"{unit} {done}",
                best=last.get("best_dev_loss"),
                auc=auc,
                curve=[record["best_dev_loss"] for record in records if "best_dev_loss" in record],
            )
            return row
        except Exception:
            return {"name": str(spec.get("name", "?")), "state": "unreadable", "progress": 0.0,
                    "at": "", "best": None, "auc": None, "curve": [], "folder": ""}
        finally:
            pass

    def m_read_phases(self) -> list[tuple[str, list[dict[str, Any]]]]:
        """Return (phase name, run rows) in order."""
        try:
            path = self.__m_root / self.PHASES_FILE
            phases: list[dict[str, Any]] = []
            if path.is_file():
                phases = list(json.loads(path.read_text(encoding="utf-8"))["phases"])
            else:
                found = sorted(self.__m_root.rglob(self.HISTORY_FILE))
                runs = [{"name": p.parent.name, "folder": str(p.parent)} for p in found]
                phases = [{"name": "Runs", "runs": runs}]
            return [
                (phase["name"], [self.m_read_run(spec) for spec in phase["runs"]])
                for phase in phases
            ]
        except Exception:
            return []
        finally:
            pass
