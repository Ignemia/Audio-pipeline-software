"""What the experiment on the graphics chip trains, and whether it is at work."""

import os
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_program import TrainingProgram


@dataclass(frozen=True)
class ExperimentPlan:
    """Its runs lie in <runs>/specialists/experiment/run<N>. Nothing there is used by the normal
    trainings, and only the button of the window starts one.
    """

    m_sound: str = "speech"
    m_networks: int = 256  # in each of the two populations
    m_scenes: int = 96  # of ten seconds, in every generation
    m_minutes: float = 60.0  # 0: until it is stopped
    m_jobs: float = 50.0  # what the jobs of the trait neurons count, in percent of all points

    SOUNDS = tuple(sound for sound in TrainingProgram.SOUNDS if sound != "noise")
    LIMITS = {"networks": (32, 2000), "scenes": (8, 512), "minutes": (0, 10_000), "jobs": (0, 100)}
    WHOLE = ("networks", "scenes")
    FOLDER = "experiment"
    RUN = "run"
    PLAN = "plan.json"
    STATE = "state.json"
    STOP = "stop"
    SILENT_SECONDS = 60.0  # after that it is not at work any more

    def __post_init__(self) -> bool:
        """Refuse what cannot be trained."""
        try:
            if self.m_sound not in self.SOUNDS:
                raise ValueError(f"There is no experiment for '{self.m_sound}'.")
            for name, (low, high) in self.LIMITS.items():
                if not low <= getattr(self, f"m_{name}") <= high:
                    raise ValueError(f"It must be from {low:g} to {high:g}.")
            return True
        except ValueError:
            raise
        finally:
            pass

    def m_typed(self, name: str, value: str) -> "ExperimentPlan":
        """Return a plan with one other value; raises ValueError saying why it is refused."""
        try:
            if name == "sound":
                return replace(self, m_sound=value.lower())
            number = float(value.strip().replace(",", ".").rstrip("% "))
        except ValueError as exc:
            raise ValueError(f"'{value}' is not a number.") from exc
        else:
            change: dict[str, Any] = {
                f"m_{name}": int(number) if name in self.WHOLE else number}
            return replace(self, **change)
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return the values for a file."""
        try:
            return {name.removeprefix("m_"): value for name, value in asdict(self).items()}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: Any) -> "ExperimentPlan":
        """Return stored values; standard ones when they are missing or damaged."""
        try:
            plan = ExperimentPlan()
            for name, value in dict(raw).items():
                plan = plan.m_typed(name, str(value))
            return plan
        except (TypeError, ValueError):
            return ExperimentPlan()
        finally:
            pass

    @staticmethod
    def s_Newest(root: Path) -> Path | None:
        """Return the folder of the last run, None before the first one."""
        try:
            runs = [path for path in (Path(root) / ExperimentPlan.FOLDER).glob(
                f"{ExperimentPlan.RUN}*") if path.name.removeprefix(ExperimentPlan.RUN).isdigit()]
            return max(runs, key=lambda path: int(path.name.removeprefix(ExperimentPlan.RUN)),
                       default=None)
        except OSError:
            return None
        finally:
            pass

    def m_begin(self, root: Path) -> Path:
        """Make the folder of a new run and write the plan into it."""
        try:
            last = self.s_Newest(root)
            number = 1 if last is None else int(last.name.removeprefix(self.RUN)) + 1
            folder = Path(root) / self.FOLDER / f"{self.RUN}{number}"
            StepFolder.s_Store(folder / self.PLAN, self.m_to_dict())
            StepFolder.s_Store(folder / self.STATE, {
                "state": "starting", "updated": time.time(), "generation": 0})
            return folder
        except OSError:
            raise
        finally:
            pass

    @staticmethod
    def s_State(folder: Path | None) -> dict[str, Any]:
        """Return what a run last told; "state" is "stopped" when it has been silent for long."""
        try:
            state = {} if folder is None else StepFolder.s_Json(folder / ExperimentPlan.STATE) or {}
            silent = time.time() - float(state.get("updated", 0.0)) > ExperimentPlan.SILENT_SECONDS
            if state.get("state") in ("starting", "running") and silent:
                state["state"] = "stopped"
            return state
        except (TypeError, ValueError):
            return {}
        finally:
            pass

    @staticmethod
    def s_IsActive(root: Path) -> bool:
        """Return whether a run is at work."""
        try:
            return ExperimentPlan.s_State(ExperimentPlan.s_Newest(root)).get("state") in (
                "starting", "running")
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Stop(folder: Path) -> bool:
        """Ask a run to end; it does so within seconds."""
        try:
            (Path(folder) / ExperimentPlan.STOP).write_text(str(os.getpid()), encoding="utf-8")
            return True
        except OSError:
            return False
        finally:
            pass
