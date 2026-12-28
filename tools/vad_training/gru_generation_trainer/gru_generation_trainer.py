"""Trains several GRUs together, generation after generation."""

import math
import pickle
import time
from pathlib import Path
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from tools.app_log import AppLog
from tools.vad_training.candidate_log import CandidateLog
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.champion_translator.utils import Translator_Pattern
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.gru_child import GruChild
from tools.vad_training.gru_converter import GruConverter
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.gru_recombiner import GruRecombiner
from tools.vad_training.gru_surge import GruSurge
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.teacher_judge import TeacherJudge
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class GruGenerationTrainer:
    """All GRUs train in one process, one step each in turn, so the training scenes are on the
    card only once. Each gets the same training time; one that is done with its steps leaves its
    time to the others. When all are done they are recombined, and the next generation starts.
    With a time limit for all together, every generation gets an equal part of what is left, and
    ends when that is used up. While the error stands still, wider networks join (GruSurge); the
    first run's settings say how. Every round starts its random networks anew.

    Never more than the wanted number of runners train at a time; the others wait for their turn.
    """

    RUNNERS: str = "runners"  # command: another number of runners, sent to any of the runs
    SOUND_SCENES: int = 48  # on which the important units are found
    RESERVED: float = 0.4  # most of the card's memory this process may take
    SCENES_SHARE: float = 0.5  # of that, for the training scenes; larger ones stay off the card
    THREADS: int = 6  # of the processor, for a GRU that trains there
    ROUND_SEEDS: int = 1000  # apart, so that no round repeats the random networks of another

    def __init__(
        self, store: FormantFeatureStore, folders: list[Path], runners: int, device: str = "",
        minutes: float = 0.0, seed: int = 0,
    ) -> None:
        """Bind the runs; device "cpu" trains on the processor and keeps every network's size.

        minutes is the time for everything, 0 means that only the steps count. seed is added
        to the number in every run's folder name, so that another training starts otherwise.
        """
        try:
            self.__m_store: FormantFeatureStore = store
            self.__m_folders: list[Path] = [Path(folder) for folder in folders]
            self.__m_runners: int = max(1, runners)
            self.__m_seed: int = seed
            self.__m_device: str = device
            self.__m_lines: list[FormantGradientTrainer] = [
                FormantGradientTrainer(store, folder) for folder in self.__m_folders
            ]
            self.__m_spent: dict[str, float] = {}  # seconds in this generation
            self.__m_limit: float = 60.0 * minutes or math.inf
            self.__m_used: float = 0.0  # seconds of the limit, without pauses
            self.__m_began: float = 0.0  # what was used when this generation started
            self.__m_part: float = math.inf  # the seconds this generation may take
            self.__m_governor: GpuGovernor | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize GruGenerationTrainer") from exc
        finally:
            pass

    def m_train(self) -> ServiceResult[str]:
        """Train every generation; each run keeps its best GRU. Returns the best one's path."""
        try:
            torch, began = TorchModuleHost().m_require("torch"), time.time()
            if self.__m_device == "cpu":
                torch.set_num_threads(self.THREADS)
            elif GpuGovernor.s_Reserve(torch, self.RESERVED):
                self.__m_governor = GpuGovernor()
            most = float("inf")
            if self.__m_governor is not None:
                card = torch.cuda.get_device_properties(0).total_memory
                most = card * self.RESERVED * self.SCENES_SHARE
            data = FormantTensorData(self.__m_store, torch, self.__m_device, most=most)
            for line, folder in zip(self.__m_lines, self.__m_folders, strict=True):
                seed = self.__m_seed + line.s_Seed(folder) + self.ROUND_SEEDS * line.s_Seed(
                    folder.parent)
                line.m_open(torch, data, seed)
                self.__m_keep_waiting([])
            if self.__m_governor is not None:
                torch.cuda.empty_cache()
            judge = TeacherJudge(torch, data, TrainingRating.s_Load(self.__m_folders[0]))
            sound = data.m_take("train", slice(self.SOUND_SCENES))[0]
            recombiner, joins = GruRecombiner(torch, judge, sound), self.__m_device != "cpu"
            pool: list[GruChild] = []
            plan = TrainingSettings.s_Load(self.__m_folders[0], "gru")
            surge = GruSurge(torch, judge, sound, self.__m_seed + self.__m_lines[0].s_Seed(
                self.__m_folders[0].parent
            ))
            last = max(line.m_generations() for line in self.__m_lines)
            for number in range(1, last + 1):
                going = [line for line in self.__m_lines
                         if line.m_is_open and number <= line.m_generations()]
                if not going:
                    break
                RunActivity.s_Say(f"training GRUs, generation {number} of {last}")
                if number > 1:
                    children = recombiner.m_breed(pool, len(going), joins)
                    if joins:
                        children = surge.m_next(pool, children, plan.m_get)
                    surge.m_note(self.__m_renew(number, going, children))
                self.__m_spent = {line.m_name: 0.0 for line in going}
                self.__m_used += time.time() - began
                self.__m_began = self.__m_used
                self.__m_part = max(1.0, self.__m_limit - self.__m_used) / (last + 1 - number)
                while self.__m_turn(going):
                    pass
                began = time.time()
                pool = [child for line in going for child in line.m_pool()]
                CandidateLog(self.__m_folders[0]).m_write(number, pool)
            result = self.__m_finish(pool, recombiner, joins)
            if not joins and result.m_is_ok():
                self.__m_copy(torch, str(result.m_get_data()), sound)
            return result
        except Exception as exc:
            AppLog.s_Failed(exc)
            for line in self.__m_lines:
                line.m_close()
            return ServiceResult.s_Err(f"GRU training failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_renew(
        self, number: int, going: list[FormantGradientTrainer], children: list[GruChild]
    ) -> dict[str, GruChild]:
        """Hand the new networks out; the runs, and so their settings, change places each time."""
        try:
            turn, handed = number % len(going), {}
            for line, child in zip(going[turn:] + going[:turn], children, strict=False):
                print(f"generation {number}, {line.m_name}: {child.m_origin}, error "
                      f"{child.m_error:.3f}", flush=True)
                line.m_begin(number, child)
                handed[line.m_name] = child
            return handed
        except Exception:
            raise
        finally:
            pass

    def __m_turn(self, going: list[FormantGradientTrainer]) -> bool:
        """Train one step of the run that had the least time; False when the generation is over."""
        try:
            for line in going:
                for command, payload in line.m_take_later():
                    if command == self.RUNNERS:
                        self.__m_runners = max(1, int(payload))
                line.m_press(
                    (self.__m_used - self.__m_began) / self.__m_part,
                    self.__m_limit - self.__m_used,
                )
            busy = [line for line in going if line.m_is_busy()]
            if not busy:
                return False
            training = busy[: self.__m_runners]
            line = min(training, key=lambda one: self.__m_spent[one.m_name])
            worked = line.m_step()
            self.__m_spent[line.m_name] += worked
            self.__m_keep_waiting(training)
            if self.__m_governor is not None:
                worked += self.__m_governor.m_rest(worked)
            self.__m_used += worked
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_keep_waiting(self, training: list[FormantGradientTrainer]) -> bool:
        """Let every open run that does not train now show that it is still there."""
        try:
            for line in self.__m_lines:
                if line.m_is_open and line not in training:
                    line.m_wait()
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_copy(self, torch: Any, path: str, sound: Any) -> bool:
        """Copy a small GRU into gated neurons, unit by unit: HYBRID starts from it as well."""
        try:
            folder = Path(path).parent
            stored = GruPlayer.s_Read(torch, Path(path))
            genome = GruConverter.s_ToEvolved(
                stored, Translator_Pattern(folder), sound.cpu().numpy()
            )
            copy = folder / ChampionSeeder.COPY
            return EvolutionRunFolder.s_Write(copy, pickle.dumps((1.0, genome))).is_file()
        except Exception as exc:
            AppLog.s_Failed(exc, "the small GRU could not be copied")
            return False
        finally:
            pass

    def __m_finish(
        self, pool: list[GruChild], recombiner: GruRecombiner, joins: bool
    ) -> ServiceResult[str]:
        """Combine a last time without training; the best run keeps the result if it is better."""
        try:
            ended = [line for line in self.__m_lines if line.m_is_open]
            final = recombiner.m_final(pool, joins) if ended and pool else None
            leader = min(ended, key=lambda line: line.m_best_error(), default=None)
            results = {
                line.m_name: line.m_close(final if line is leader else None)
                for line in self.__m_lines
            }
            for result in results.values():
                print(result.m_get_message(), flush=True)
            if leader is not None:
                return results[leader.m_name]
            return next(iter(results.values()))
        except Exception:
            raise
        finally:
            pass
