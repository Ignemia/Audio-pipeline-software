"""The process of the experiment: networks with trait neurons against normal ones."""

import json
import os
import random
import time
from pathlib import Path
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.answer_side import AnswerSide
from tools.vad_training.chip_population import ChipPopulation
from tools.vad_training.experiment_plan import ExperimentPlan
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.specialist_feature_store import SpecialistFeatureStore
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Spawn
from tools.vad_training.training_settings import TrainingSettings


class AnswerExperiment:
    """Runs only on the graphics chip inside the processor. Goals, prices, the lookback time and
    the numbers of NEAT are those that are set for the first stage of the sound. Traits, gates and
    growth are off, so that the two populations differ in one thing only.
    """

    COMMAND: str = "experiment"
    LOG: str = "log.txt"
    HISTORY: str = "history.jsonl"
    POOL: int = 4000  # scenes that stay in memory
    FIXED: int = 96  # scenes that judge the best networks, always the same
    OFF: dict[str, float] = {"trait_chance": 0, "gate_links": 0, "grow_after": 0, "batches": 1}
    GOALS: StepGoals = StepGoals(m_right=75.0, m_own=80.0, m_others=50.0, m_noise=70.0)

    def __init__(self, folder: Path, data_dir: Path) -> None:
        """Bind the folder of the run, which has its plan, and the scenes."""
        try:
            self.__m_folder: Path = Path(folder)
            self.__m_root: Path = self.__m_folder.parents[1]
            self.__m_data: Path = Path(data_dir)
            self.__m_plan: ExperimentPlan = ExperimentPlan.s_FromDict(
                StepFolder.s_Json(self.__m_folder / ExperimentPlan.PLAN) or {})
            self.__m_state: dict[str, Any] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize AnswerExperiment") from exc
        finally:
            pass

    @staticmethod
    def s_Start(folder: Path, data_dir: Path) -> int:
        """Start the process of a run in the background; returns its number."""
        try:
            repo, folder = Path(__file__).resolve().parents[3], Path(folder).resolve()
            with open(folder / AnswerExperiment.LOG, "ab") as log:
                return Queue_Spawn([
                    TrainingRunQueue.s_Python(), str(repo / TrainingRunQueue.CLI),
                    AnswerExperiment.COMMAND, "--data", str(Path(data_dir).resolve()), "--run",
                    str(folder)], repo, log).pid
        except OSError:
            raise
        finally:
            pass

    def __m_tell(self, **values: Any) -> bool:
        """Write down how it stands."""
        try:
            self.__m_state.update(values, updated=time.time(), pid=os.getpid())
            return StepFolder.s_Store(self.__m_folder / ExperimentPlan.STATE,
                                      self.__m_state).is_file()
        except OSError:
            return False
        finally:
            pass

    def __m_is_stopped(self) -> bool:
        """Return whether the user has pressed Stop."""
        try:
            return (self.__m_folder / ExperimentPlan.STOP).is_file()
        except OSError:
            return False
        finally:
            pass

    def __m_program(self) -> tuple[TrainingProgram, StepFolder | None]:
        """Return the newest program and its first step for the sound, if it has one."""
        try:
            rounds = [path for path in self.__m_root.glob("round*") if path.is_dir()
                      and path.name.removeprefix("round").isdigit()]
            for path in sorted(rounds, key=lambda one: -int(one.name.removeprefix("round"))):
                program = StepFolder.s_Program(path)
                if program is not None and program.m_rows and (
                    self.__m_plan.m_sound in program.m_rows[0]):
                    return program, StepFolder.s_Of(path, self.__m_plan.m_sound, 1)
            return TrainingProgram(), None
        except OSError:
            return TrainingProgram(), None
        finally:
            pass

    def __m_rule(self, home: StepFolder | None) -> TrainingRating:
        """Return the rule of the sound's first stage; one with goals when it asks for none."""
        try:
            rule = TrainingRating() if home is None else StageRule.s_Of(home)
            if rule.m_has_goals():
                return rule
            made = SpecialistRule.s_Make(TrainingRating(), goals=self.GOALS)
            made.m_extras = self.GOALS.m_extras(
                StageRule.s_Price(self.__m_root), StudioSettings(self.__m_root).m_scheme(
                    StudioSettings.WHOLE))
            return made
        except Exception:
            raise
        finally:
            pass

    def __m_scenes(self, program: TrainingProgram) -> dict[str, tuple[np.ndarray, np.ndarray]]:
        """Load a part of the scenes for training and the fixed ones."""
        try:
            sound, name = program.m_sounds[self.__m_plan.m_sound], self.__m_plan.m_sound
            NetworkShape.s_Use(sound.m_times(), single=True)
            store = SpecialistFeatureStore(
                self.__m_data / "features", MethodHandover.s_Kind(name), sound.m_times(),
                sound.m_apart, StudioSettings(self.__m_root).m_mix(name))
            found = {}
            for split, most in (("train", self.POOL), ("dev", self.FIXED)):
                loaded = store.m_get(split)
                data = loaded.m_get_data()
                if loaded.m_is_err() or data is None:
                    raise ValueError(loaded.m_get_message())
                pick = np.sort(np.random.default_rng(0).permutation(len(data[0]))[:most])
                found[split] = data[0][pick].astype(np.float32), data[1][pick]
            return found
        except Exception:
            raise
        finally:
            pass

    def m_run(self) -> int:
        """Train until the time is up or Stop was pressed; returns the exit code."""
        try:
            self.__m_tell(state="starting", generation=0, sound=self.__m_plan.m_sound)
            program, home = self.__m_program()
            rule, scenes = self.__m_rule(home), self.__m_scenes(program)
            heard = scenes["train"][0].reshape(-1, scenes["train"][0].shape[-1])
            chip = ChipPopulation(heard.mean(axis=0), heard.std(axis=0) + 1e-3)
            settings = TrainingSettings.s_Load(self.__m_root, "neat")
            settings.m_change({**self.OFF, "population": self.__m_plan.m_networks})
            first = StudioSettings(self.__m_root).m_first()
            sides = []
            for name in AnswerSide.SIDES:
                random.seed(0)  # the same luck for both
                np.random.seed(0)
                sides.append(AnswerSide(name, self.__m_folder, rule, settings, first,
                                        self.__m_plan.m_jobs / 100.0))
            self.__m_tell(state="running", chip=chip.m_name(), times=NetworkShape.s_Lookback())
            return self.__m_train(chip, scenes, sides)
        except Exception as exc:
            AppLog.s_Failed(exc, "the experiment failed")
            self.__m_tell(state="failed", problem=str(exc))
            return 1
        finally:
            pass

    def __m_train(
        self, chip: ChipPopulation, scenes: dict[str, tuple[np.ndarray, np.ndarray]],
        sides: list[AnswerSide],
    ) -> int:
        """Generation after generation, both populations in turn on the same scenes."""
        try:
            dice, began, generation = np.random.default_rng(1), time.time(), 0
            limit = 60.0 * self.__m_plan.m_minutes
            sound, labels = scenes["train"]
            while not self.__m_is_stopped() and not (limit and time.time() - began >= limit):
                since = time.time()
                pick = dice.choice(len(sound), min(len(sound), self.__m_plan.m_scenes), False)
                chip.m_hear(sound[pick], labels[pick])
                for side in sides:
                    side.m_test(chip)
                    self.__m_tell(seconds=time.time() - began)
                chip.m_hear(*scenes["dev"])
                facts = {side.m_name: side.m_judge(chip) for side in sides}
                for side in sides:
                    side.m_breed()
                spent, generation = time.time() - since, generation + 1
                with open(self.__m_folder / self.HISTORY, "a", encoding="utf-8") as handle:
                    handle.write(json.dumps({
                        "generation": generation, "seconds": round(spent, 2),
                        **{name: fact["points"] for name, fact in facts.items()}}) + "\n")
                self.__m_tell(generation=generation, sides=facts, pace=round(spent, 2),
                              seconds=time.time() - began)
            self.__m_tell(state="stopped" if self.__m_is_stopped() else "finished")
            return 0
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_History(folder: Path) -> list[dict[str, Any]]:
        """Return the points of both populations by generation; a half written line is left out."""
        try:
            lines = (Path(folder) / AnswerExperiment.HISTORY).read_text(
                encoding="utf-8").splitlines()
            found = []
            for line in lines:
                try:
                    found.append(dict(json.loads(line)))
                except ValueError:
                    continue
            return found
        except OSError:
            return []
        finally:
            pass
