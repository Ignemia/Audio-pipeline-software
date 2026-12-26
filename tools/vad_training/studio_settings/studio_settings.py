"""What holds for the whole specialists' application, whatever program it plays."""

import json
import shutil
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.scene_mix import SceneMix
from tools.vad_training.training_settings import TrainingSettings


class StudioSettings:
    """Lives in <runs>/specialists. A training reads it when it begins.

    The settings of the methods and of the graphics card have files of their own there, in the
    form that the other window uses for its own rounds.
    """

    FILE: str = "studio.json"
    MIXES: str = "mixes"
    KEEP: str = "keep_all"  # every network of every generation, not only parents and the best
    RANDOM: str = "random_start"  # percent of a NEAT round's first networks that are new
    MOST_RANDOM: float = 95.0
    FAVOURED: str = "favoured"  # trainings whose networks come first, "round5/*/stage1-5"
    FAVOUR: str = "favour"  # percent of the parents of a NEAT round that come from them
    NORMAL: str = "normal_rounds"  # NEAT may begin from networks of the normal rounds
    POINTS: str = "points"  # what a perfect value of each goal brings
    STANDARD: dict[str, Any] = {
        KEEP: True, RANDOM: 50.0, FAVOURED: [], FAVOUR: 75.0, MIXES: {}, POINTS: {},
        NORMAL: True,
    }
    WHOLE: str = "whole"  # the mix of the joined and of the smaller network

    def __init__(self, root: Path) -> None:
        """Read the file; what is missing or damaged has its standard value."""
        try:
            self.m_root: Path = Path(root)
            self.__m_values: dict[str, Any] = dict(self.STANDARD)
            path = self.m_root / self.FILE
            if path.is_file():
                stored = json.loads(EvolutionRunFolder.s_Read(path))
                self.__m_values.update({name: stored[name] for name in self.STANDARD
                                        if isinstance(stored.get(name), type(self.STANDARD[name]))})
        except (OSError, ValueError, AttributeError):
            self.__m_values = dict(self.STANDARD)
        finally:
            pass

    def m_get(self, name: str) -> Any:
        """Return a value."""
        try:
            return self.__m_values[name]
        except KeyError as exc:
            raise ValueError(f"there is no setting '{name}'") from exc
        finally:
            pass

    def m_set(self, name: str, value: Any) -> bool:
        """Store a value."""
        try:
            if name not in self.STANDARD:
                raise ValueError(f"there is no setting '{name}'")
            self.__m_values[name] = value
            self.m_root.mkdir(parents=True, exist_ok=True)
            content = json.dumps(self.__m_values, indent=1).encode("utf-8")
            return EvolutionRunFolder.s_Write(self.m_root / self.FILE, content).is_file()
        except Exception:
            raise
        finally:
            pass

    def m_mix(self, name: str) -> SceneMix:
        """Return the scenes a sound, or the whole network (WHOLE), trains with."""
        try:
            return SceneMix.s_FromDict(self.__m_values[self.MIXES].get(name, {}))
        except ValueError:
            return SceneMix()
        finally:
            pass

    def m_set_mix(self, name: str, mix: SceneMix) -> bool:
        """Store a mix; it counts from the next training on."""
        try:
            return self.m_set(self.MIXES, {**self.__m_values[self.MIXES], name: mix.m_to_dict()})
        except Exception:
            raise
        finally:
            pass

    def m_points(self) -> dict[str, float]:
        """Return how the goals share the points; what is missing or damaged is standard."""
        try:
            stored = self.__m_values[self.POINTS]
            return {name: float(stored[name]) if isinstance(stored.get(name), int | float)
                    else standard for name, standard in GoalPoints.STANDARD.items()}
        except Exception:
            raise
        finally:
            pass

    def m_set_points(self, points: dict[str, float]) -> bool:
        """Store what the goals bring; a training takes it when it begins."""
        try:
            if set(points) != set(GoalPoints.STANDARD) or min(points.values()) < 0.0:
                raise ValueError("every goal needs points, 0 or more")
            return self.m_set(self.POINTS, dict(points))
        except Exception:
            raise
        finally:
            pass

    def m_mark(self, folder: Path) -> bool:
        """Tell the training in a folder whether to keep every network."""
        try:
            mark = Path(folder) / PopulationLog.KEEP_ALL
            if self.__m_values[self.KEEP]:
                mark.touch()
            else:
                mark.unlink(missing_ok=True)
            return bool(self.__m_values[self.KEEP])
        except Exception:
            raise
        finally:
            pass

    def m_take_methods(self, runs: Path) -> bool:
        """Begin with the numbers of the other window; from then on they are separate."""
        try:
            copied = False
            for name in (TrainingSettings.FILE, RoundClock.FILE):
                own, others = self.m_root / name, Path(runs) / name
                if not own.is_file() and others.is_file():
                    self.m_root.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(others, own)
                    copied = True
            return copied
        except OSError:
            return False
        finally:
            pass
