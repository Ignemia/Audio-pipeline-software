"""Reads what training runs write, for the window."""

import json
import math
import time
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store.utils import (
    Run_End_Reason,
    Run_Gru_At,
    Run_Network_Size,
    Run_Old_Steps,
    Run_Seconds_Left,
    Run_Time_Left,
)
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.training_settings import TrainingSettings


class EvolutionRunStore:
    """Phases come from <root>/phases.json; without one, the standard plan is offered.

    Each run is a folder with a history.jsonl and, for runs of this version, a status.json.
    Reading never writes, so the window cannot disturb training. Earlier rounds stay in the same
    file, marked with "round": they are shown but never trained.
    """

    PHASES_FILE: str = "phases.json"
    HISTORY_FILE: str = "history.jsonl"
    MODEL_FILES: tuple[str, ...] = ("best_model.json", "best_model_view.json")
    IDLE_SECONDS: float = 120.0
    FIRST_SECONDS: float = 900.0  # nobody knows yet how long a generation of this run takes
    SEEDS: int = 5
    GRU_SEEDS: int = 5
    PLAN: tuple[tuple[str, str, int], ...] = (
        ("NEAT", "neat", 15), ("GRU", "gru", 15), ("HYBRID", "hybrid", 15),
    )

    def __init__(self, root: Path) -> None:
        """Bind the folder that holds the runs."""
        try:
            self.m_root: Path = Path(root)
            self.__m_cache: dict[str, tuple[float, int, list[dict[str, Any]]]] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize EvolutionRunStore") from exc
        finally:
            pass

    def m_folder(self, spec: dict[str, Any]) -> Path:
        """Return the folder of a planned run (absolute, or under the root)."""
        try:
            folder = Path(spec.get("folder", spec["name"]))
            return folder if folder.is_absolute() else self.m_root / folder
        except Exception as exc:
            raise ValueError(f"unusable run entry: {exc}") from exc
        finally:
            pass

    def m_read_history(self, folder: Path) -> list[dict[str, Any]]:
        """Return the records of one run; damaged or half-written lines are skipped."""
        try:
            path = Path(folder) / self.HISTORY_FILE
            facts = path.stat()
            known = self.__m_cache.get(str(path))
            if known is not None and known[:2] == (facts.st_mtime, facts.st_size):
                return known[2]
            records = []
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    AppLog.s_Expected(exc, None)
                    continue
            self.__m_cache[str(path)] = (facts.st_mtime, facts.st_size, records)
            return records
        except OSError as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def m_read_model(self, folder: Path) -> dict[str, Any] | None:
        """Return the run's front runner as a drawable network, or None while there is none.

        The dict holds layers, links [target, source column, weight], gates (the same for
        the hold and for the reset gates), inputs, outputs, bias and leak (when the nodes have
        them), kind, generation and dev_auc.
        """
        try:
            for name in self.MODEL_FILES:
                path = Path(folder) / name
                if not path.is_file():
                    continue
                document = json.loads(EvolutionRunFolder.s_Read(path))
                if "networks" not in document:
                    return document
                network = document["networks"]["main"]
                note = document.get("metadata", {})
                return {
                    "inputs": len(network["mean"]),
                    "outputs": int(network["outputs"]),
                    "layers": network["layers"],
                    "links": network["links"],
                    "lookback_ms": network.get("lookback_ms", []),
                    "gates": [network.get(name, []) for name in ("hold_links", "reset_links")],
                    "leak": network["leak"],
                    "bias": network.get("bias"),
                    "kind": note.get("kind", "neat"),
                    "generation": note.get("generations"),
                    "dev_auc": float(note["dev_auc"]) if "dev_auc" in note else None,
                }
            return None
        except Exception as exc:
            return AppLog.s_Handled(exc, None)
        finally:
            pass

    def m_read_run(self, spec: dict[str, Any]) -> dict[str, Any]:
        """Return what the window shows for one planned run."""
        folder = self.m_root / str(spec.get("folder", spec.get("name", "?")))
        try:
            folder = self.m_folder(spec)
            records = self.m_read_history(folder)
            status = EvolutionRunFolder(folder).m_read_status()
            facts = status.get("facts") or {}
            kind = spec.get("kind")
            minutes, wanted, patience = float(spec.get("minutes", 0)), 0, 0
            per, total = 0, 0  # steps of one GRU generation and their number
            if kind is not None:
                own = (folder / TrainingSettings.FILE).is_file()
                plan = TrainingSettings.s_Load(self.m_root, kind, str(spec["name"]))
                if own:
                    plan = TrainingSettings.s_Load(folder, kind)
                minutes = plan.m_get("minutes")
                patience = int(plan.m_get("patience")) if kind == "gru" else 0
                if kind != "gru":
                    wanted = int(plan.m_get("generations"))
                else:
                    old = Run_Old_Steps(folder / TrainingSettings.FILE) if own else None
                    if old is None:
                        per, total = int(plan.m_get("steps")), int(plan.m_get("generations"))
                    wanted = per * total if old is None else old
            row: dict[str, Any] = {
                "name": spec["name"], "folder": str(folder), "spec": spec, "status": status,
                "state": "waiting", "progress": 0.0, "at": "not started", "best": None,
                "auc": None, "facts": facts, "rating": None, "resonance": None, "curve": [],
                "seconds_left": 60.0 * (minutes or 60.0), "size": None, "ended": "", "done": 0,
                "left": "", "rest": None,
            }
            origin = folder / "champion.json"
            if origin.is_file():
                row["origin"] = json.loads(origin.read_text(encoding="utf-8")).get("name", "")
            if "state" in status:
                row.update(state=self.__m_state(status, records), at="starting")
                row["ended"] = Run_End_Reason(row, minutes, wanted, patience)
            planned = 0.0 if kind is None else 60.0 * minutes
            pace = float(records[-1].get("seconds", 0.0)) if records else 0.0
            row["left"] = Run_Time_Left(row, planned, pace)
            row["rest"] = Run_Seconds_Left(row, pace)
            if not records:
                if per and "generation" in status:
                    row["at"] = Run_Gru_At(row, {}, per, total)
                return row
            last = records[-1]
            gradient = "step" in last
            done = int(last["step"]) if gradient else int(last["generation"]) + 1
            unit = "Step" if gradient else "Generation"
            model = self.m_read_model(folder) or {}
            row.update(
                at=f"{unit} {done:,}", done=done, size=Run_Network_Size(model),
                best=last.get("best_dev_loss"),
                auc=model.get("dev_auc") or last.get("best_auc") or last.get("dev_auc"),
                curve=[record["best_dev_loss"] for record in records if "best_dev_loss" in record],
            )
            staged = per and ("generation" in last or "generation" in status)
            if facts:
                rule = TeacherRating.s_LoadFor(self.m_root, spec)
                row.update(auc=rule.s_Opening(facts), resonance=rule.m_resonance(facts),
                           rating=rule.m_rate(facts))
            if not status or "state" not in status:
                self.__m_guess(row, spec, folder, done, gradient)
                row["left"] = ""  # it predates status files: what it has left is unknown
            else:
                endless = kind is not None and not minutes  # only steps or generations count
                budget = math.inf if endless else max(1.0, 60.0 * (minutes or 60.0))
                used = float(status.get("trained_seconds", 0.0))
                over = row["state"] == "finished"
                row["ended"] = Run_End_Reason(row, minutes, wanted, patience)
                row["progress"] = 1.0 if over else min(0.999, used / budget)
                row["seconds_left"] = 0.0 if over else max(0.0, budget - used)
                if wanted:
                    row["at"] += f" of {wanted:,}"
                    if staged:
                        row["at"] = Run_Gru_At(row, last, per, total)
                    if not over:
                        row["progress"] = min(0.999, max(row["progress"], done / wanted))
                        pace = used / max(1, done)
                        rest = pace * max(0, wanted - done)
                        row["seconds_left"] = min(row["seconds_left"], rest)
                if not over and status.get("left_seconds") is not None:  # of all GRUs together
                    row["seconds_left"] = float(status["left_seconds"])
            return row
        except Exception as exc:
            AppLog.s_Failed(exc)
            return {"name": str(spec.get("name", "?")), "state": "failed", "progress": 0.0,
                    "at": "unreadable", "best": None, "auc": None, "curve": [],
                    "folder": str(folder), "spec": spec, "status": {}, "seconds_left": 0.0,
                    "facts": {}, "rating": None,
                    "resonance": None, "size": None, "ended": "", "done": 0, "left": "",
                    "rest": None}
        finally:
            pass

    def __m_state(self, status: dict[str, Any], records: list[dict[str, Any]]) -> str:
        """Return the reported state, or "interrupted" when a live run went silent."""
        try:
            state = str(status.get("state", "waiting"))
            pace = float(records[-1].get("seconds", 0.0)) if records else 0.0
            silent = time.time() - float(status.get("updated", 0.0))
            limit = max(self.IDLE_SECONDS, 15.0 * pace) if records else self.FIRST_SECONDS
            if status.get("waiting"):  # it has nothing new to say while others train
                limit = max(limit, self.FIRST_SECONDS)
            if state in ("running", "paused") and silent > limit:
                return "interrupted"
            return state
        except Exception as exc:
            return AppLog.s_Handled(exc, "failed")
        finally:
            pass

    def __m_guess(
        self, row: dict[str, Any], spec: dict[str, Any], folder: Path, done: int, gradient: bool
    ) -> bool:
        """Fill state and progress of a run that predates status files."""
        try:
            target = int(spec.get("steps" if gradient else "generations", 0))
            age = time.time() - (folder / self.HISTORY_FILE).stat().st_mtime
            over = age > self.IDLE_SECONDS or bool(target and done >= target)
            row["state"] = "finished" if over else "running"
            row["progress"] = 1.0 if over else (min(1.0, done / target) if target else 0.0)
            row["seconds_left"] = 0.0 if over else row["seconds_left"]
            if target:
                row["at"] += f" of {target:,}"
            return True
        except Exception:
            raise
        finally:
            pass

    def m_read_plan(self) -> list[dict[str, Any]]:
        """Return the phases with their planned runs."""
        try:
            path = self.m_root / self.PHASES_FILE
            if path.is_file():
                return list(json.loads(EvolutionRunFolder.s_Read(path))["phases"])
            return self.__m_fresh_plan("")
        except (OSError, ValueError, KeyError) as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def __m_fresh_plan(self, prefix: str) -> list[dict[str, Any]]:
        """Return the standard plan with its runs in folders under prefix."""
        try:
            plan = []
            for title, kind, minutes in self.PLAN:
                runs = []
                for seed in range(self.GRU_SEEDS if kind == "gru" else self.SEEDS):
                    run = {"name": f"{title} {seed + 1}", "folder": f"{prefix}{kind}_seed{seed}",
                           "kind": kind, "seed": seed, "minutes": minutes}
                    if kind == "hybrid":
                        run["source"] = f"{prefix}neat_seed{seed}"
                    runs.append(run)
                plan.append({"name": title, "runs": runs})
            return plan
        except Exception:
            raise
        finally:
            pass

    def m_get_round(self) -> int:
        """Return the number of the current round."""
        try:
            path = self.m_root / self.PHASES_FILE
            if not path.is_file():
                return 1
            return int(json.loads(EvolutionRunFolder.s_Read(path)).get("round", 1))
        except (OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, 1)
        finally:
            pass

    def m_new_round(self) -> int:
        """File the current round away and plan the next one; returns the new number."""
        try:
            path = self.m_root / self.PHASES_FILE
            number, phases = 1, self.__m_fresh_plan("")
            if path.is_file():  # an error here must not count as "round 1": it would be reused
                known = json.loads(EvolutionRunFolder.s_Read(path))
                number, phases = int(known.get("round", 1)), list(known["phases"])
            runs = [
                {"name": run["name"], "folder": run.get("folder", run["name"]),
                 "minutes": run.get("minutes", 0), "method": run.get("kind", "neat")}
                for phase in phases if not phase.get("round") for run in phase["runs"]
                if (self.m_folder(run) / self.HISTORY_FILE).is_file()
            ]
            if not runs:
                raise ValueError("This round has no results yet, so there is nothing to file away")
            earlier = [phase for phase in phases if phase.get("round")]
            done = {"name": f"Round {number}", "round": True, "runs": runs}
            plan = self.__m_fresh_plan(f"round{number + 1}/")
            document = {"round": number + 1, "phases": [*plan, done, *earlier]}
            EvolutionRunFolder.s_Write(path, json.dumps(document, indent=1).encode("utf-8"))
            return number + 1
        except ValueError:
            raise
        finally:
            pass

    def m_read_rounds(self) -> list[tuple[str, list[dict[str, Any]]]]:
        """Return every round, newest first: the current one as a whole, then the filed ones."""
        try:
            phases = self.m_read_plan()
            current = [self.m_read_run(spec) for phase in phases if not phase.get("round")
                       for spec in phase["runs"]]
            rounds = [(f"Round {self.m_get_round()} (current)", current)]
            rounds += [(phase["name"], [self.m_read_run(spec) for spec in phase["runs"]])
                       for phase in phases if phase.get("round")]
            return rounds
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_read_phases(self) -> list[tuple[str, list[dict[str, Any]]]]:
        """Return (phase name, run rows) of the current round."""
        try:
            return [
                (phase["name"], [self.m_read_run(spec) for spec in phase["runs"]])
                for phase in self.m_read_plan() if not phase.get("round")
            ]
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass
