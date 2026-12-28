"""What holds for the whole specialists' application, whatever program it plays."""

import json
import shutil
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.first_population import FirstPopulation
from tools.vad_training.point_scheme import PointScheme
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
    FIRST: str = "first"  # what new networks of NEAT look like, see FirstPopulation
    EXPERIMENT: str = "experiment"  # see ExperimentPlan
    NORMAL: str = "normal_rounds"  # NEAT may begin from networks of the normal rounds
    POINTS: str = "points"  # the split of STAGE, before there were schemes
    SCHEMES: str = "schemes"
    STAGE: str = "stage"
    GRU: str = "gru"
    SIZES: str = "sizes"  # what the size costs, for SINGLE and WHOLE, see SizeRule
    PRICE: str = "price"  # what the neurons cost, see NeuronPrice
    SINGLE: str = "single"  # networks for one voice, and the noise network
    TEACHER: str = "teacher"  # how a GRU with all answers is rated, see TrainingRating
    NOISE: dict[str, float] = {
        "gru_noise_most": 0.4, "gru_noise_cost": 0.1, "gru_noise_error": 0.125,
    }
    STANDARD: dict[str, Any] = {
        KEEP: True, RANDOM: 50.0, FAVOURED: [], FAVOUR: 75.0, MIXES: {}, POINTS: {},
        NORMAL: True, SCHEMES: {}, TEACHER: {}, SIZES: {}, PRICE: {}, FIRST: {}, EXPERIMENT: {},
    }
    WHOLE: str = "whole"  # the mix of the combined networks; the rating of a whole network

    def __init__(self, root: Path) -> None:
        """Read the file; what is missing or damaged has its standard value."""
        try:
            self.m_root: Path = Path(root)
            self.__m_values: dict[str, Any] = dict(self.STANDARD)
            self.__m_load()
        except Exception as exc:
            raise RuntimeError("Failed to initialize StudioSettings") from exc
        finally:
            pass

    def __m_load(self) -> bool:
        """Take over what the file holds now."""
        try:
            path = self.m_root / self.FILE
            if path.is_file():
                stored = json.loads(EvolutionRunFolder.s_Read(path))
                self.__m_values.update({name: stored[name] for name in self.STANDARD
                                        if isinstance(stored.get(name), type(self.STANDARD[name]))})
            return path.is_file()
        except (OSError, ValueError, AttributeError) as exc:
            return AppLog.s_Expected(exc, False)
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
        """Store a value; the others stay as they are in the file, whoever wrote them."""
        try:
            if name not in self.STANDARD:
                raise ValueError(f"there is no setting '{name}'")
            self.__m_load()
            self.__m_values[name] = value
            self.m_root.mkdir(parents=True, exist_ok=True)
            AppLog.s_Debug("setting stored", name=name, value=value)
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
        except ValueError as exc:
            return AppLog.s_Expected(exc, SceneMix())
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

    def m_scheme(self, name: str) -> PointScheme:
        """Return how one of the ratings (WHOLE, STAGE, GRU) gives points.

        GRUs are rated like the others in their stage until they have a scheme of their own.
        """
        try:
            known = self.__m_values[self.SCHEMES]
            if name == self.GRU and name not in known:
                name = self.STAGE
            if name == self.STAGE and name not in known:  # stored before there were schemes
                return PointScheme.s_FromDict({"split": self.__m_values[self.POINTS]})
            return PointScheme.s_FromDict(known.get(name))
        except Exception:
            raise
        finally:
            pass

    def m_set_scheme(self, name: str, scheme: PointScheme | None) -> bool:
        """Store how a rating gives points; None: like the others again. Trainings take it when
        they begin.
        """
        try:
            known = {one: raw for one, raw in self.__m_values[self.SCHEMES].items() if one != name}
            if scheme is not None:
                known[name] = scheme.m_to_dict()
            return self.m_set(self.SCHEMES, known)
        except Exception:
            raise
        finally:
            pass

    def m_first(self) -> FirstPopulation:
        """Return what the new networks of a NEAT training look like."""
        try:
            return FirstPopulation.s_FromDict(self.m_get(self.FIRST))
        except Exception:
            raise
        finally:
            pass

    def m_teacher(self) -> dict[str, float]:
        """Return the noise limits of a GRU with all answers, standard where none is stored."""
        try:
            stored = self.__m_values[self.TEACHER]
            return {one: float(stored[one]) if isinstance(stored.get(one), int | float) else value
                    for one, value in self.NOISE.items()}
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
        except OSError as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass
