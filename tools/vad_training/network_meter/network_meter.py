"""Measures any network of a training as its best one is measured."""

import ctypes
import json
import pickle
import sys
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_neat_trainer.utils import Formant_Band_Targets
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.sound_plan import SoundPlan
from tools.vad_training.specialist_feature_store import SpecialistFeatureStore
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure


class NetworkMeter:
    """For a process of its own: it uses the processor only, the card belongs to the trainings.

    A task is a dict: data and folder (of the training), column, and network, the pickled genome,
    or gru, the file with the values of a GRU. The scenes stay in memory for the next one.
    """

    THREADS: int = 2
    CALM: int = 0x4000  # Windows: below the priority of what somebody works with
    MOST_KEPT: int = 6  # sets of scenes
    __s_m_scenes: dict[tuple[Any, ...], tuple[np.ndarray, np.ndarray, np.ndarray]] = {}

    @staticmethod
    def s_Begin() -> bool:
        """Leave the computer to the trainings and to its user."""
        try:
            TorchModuleHost().m_require("torch").set_num_threads(NetworkMeter.THREADS)
            if sys.platform == "win32":
                kernel = ctypes.WinDLL("kernel32")
                kernel.GetCurrentProcess.restype = ctypes.c_void_p
                kernel.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
                return bool(kernel.SetPriorityClass(kernel.GetCurrentProcess(), NetworkMeter.CALM))
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)  # it works without
        finally:
            pass

    @staticmethod
    def s_Measure(task: dict[str, Any]) -> dict[str, Any]:
        """Return facts, rating and size, as the training writes them; raises when it cannot."""
        try:
            folder, column = Path(task["folder"]), str(task["column"])
            home = NetworkMeter.s_Home(folder)
            program = None if home is None else StepFolder.s_Program(home.m_round)
            plan = program.m_sounds.get(column) if program is not None else None
            alone, plan = column in TrainingProgram.SOUNDS, plan or SoundPlan()
            stored = (folder / MethodHandover.MODEL).is_file()
            times = MethodHandover.s_Times(folder) if stored or not alone else plan.m_times()
            NetworkShape.s_Use(times, single=alone)
            scenes = NetworkMeter.s_Scenes(
                Path(task["data"]), column if alone else "", times, plan.m_apart)
            rule = NetworkMeter.s_Rule(folder, home, alone)
            jobs: dict[str, float] = {}
            if task.get("gru"):
                answers, size = NetworkMeter.s_AskGru(folder, Path(task["gru"]), scenes[0])
            else:
                genome = pickle.loads(task["network"])  # made by the window from our own files
                answers = NetworkMeter.s_AskEvolved(folder, genome, scenes[0])
                size = dict(Population_Size(genome))
                jobs = NetworkMeter.s_Jobs(folder, genome, scenes)
            facts = {**Rating_Measure(answers, *scenes[1:], rule), **size}
            status = EvolutionRunFolder(folder).m_read_status()
            floor = (status.get("facts") or {}).get("floor")  # of the average voice
            facts.update(jobs)
            facts["floor"] = floor
            return {"facts": facts,
                    "rating": None if alone or floor is None else rule.m_rate(facts),
                    "size": NetworkMeter.s_Share(home, status, size)}
        except Exception as exc:
            raise ValueError(f"this network cannot be measured: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Home(folder: Path) -> StepFolder | None:
        """Return the step that a folder belongs to; it may lie inside the step's own folder."""
        try:
            for place in (folder, folder.parent):
                if place.name.startswith(StepFolder.PREFIX):
                    return StepFolder(place)
            return None
        except ValueError as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    @staticmethod
    def s_Rule(folder: Path, home: StepFolder | None, alone: bool) -> TrainingRating:
        """Return the rule that the training was judged by, else the one of its stage."""
        try:
            if (folder / TrainingRating.FILE).is_file():
                return TrainingRating.s_Load(folder)
            if home is not None:
                return StageRule.s_Of(home) if alone else StageRule.s_Whole(home.m_root)
            rule = TrainingRating.s_Load(folder.parents[2])
            return SpecialistRule.s_Make(rule) if alone else rule
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Scenes(
        data: Path, sound: str, times: tuple[float, ...], apart: float
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return the scenes that judge a sound's networks, or with "" those of all sounds."""
        try:
            name, known = (str(data), sound, times, apart), NetworkMeter.__s_m_scenes
            if name not in known:
                home = data / "features"
                store = SpecialistFeatureStore(
                    home, MethodHandover.s_Kind(sound), times, apart,
                ) if sound else FormantFeatureStore(home, lookback_ms=times)
                loaded = store.m_get("dev")
                found = loaded.m_get_data()
                if found is None:
                    raise ValueError(loaded.m_get_message())
                if len(known) >= NetworkMeter.MOST_KEPT:
                    known.clear()
                known[name] = (found[0], found[1], Formant_Band_Targets(found[2]))
            return known[name]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Scale(folder: Path, inputs: int) -> tuple[np.ndarray, np.ndarray]:
        """Return how the training scales what its networks hear.

        It writes that down with its first complete generation. Before that the newest training of
        the same sound tells it: the scenes that they learn from are the same.
        """
        try:
            others = sorted(folder.parent.parent.parent.glob(
                f"round*/{folder.parent.name}/{StepFolder.PREFIX}*/{MethodHandover.MODEL}"),
                key=lambda path: path.stat().st_mtime, reverse=True)
            for path in (folder / MethodHandover.MODEL, *others):
                if path.is_file():
                    model = json.loads(EvolutionRunFolder.s_Read(path))
                    network = model[N.KEY_NETWORKS][N.MAIN_NETWORK]
                    if len(network["mean"]) == inputs:
                        return np.array(network["mean"]), np.array(network["std"])
            raise ValueError("its first generation is not complete")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_AskEvolved(folder: Path, genome: Any, features: np.ndarray) -> np.ndarray:
        """Return the outputs of an evolved network, (scenes, hops, outputs)."""
        try:
            torch = TorchModuleHost().m_require("torch")
            mean, std = NetworkMeter.s_Scale(folder, features.shape[-1])
            sound = torch.from_numpy(((features - mean) / std).astype(np.float32))
            network = EvolvedTorchNetwork(torch, [genome], features.shape[-1], "cpu")
            with torch.no_grad():
                return np.asarray(network.m_forward(sound)[0].numpy())
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Jobs(
        folder: Path, genome: Any, scenes: tuple[np.ndarray, np.ndarray, np.ndarray]
    ) -> dict[str, float]:
        """Return how well the trait neurons do their jobs; empty for a network without."""
        try:
            if not getattr(genome, "answers", ()):
                return {}
            mean, std = NetworkMeter.s_Scale(folder, scenes[0].shape[-1])
            evaluator = PopulationEvaluator(mean, std, "cpu")
            evaluator.m_compile([genome])
            return evaluator.m_job_facts(scenes[0], scenes[1])
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_AskGru(
        folder: Path, values: Path, features: np.ndarray
    ) -> tuple[np.ndarray, dict[str, Any]]:
        """Return the outputs of a kept GRU; in training a GRU pays nothing for its size."""
        try:
            torch = TorchModuleHost().m_require("torch")
            best = GruPlayer.s_Read(torch, folder / MethodHandover.GRU_MODEL)
            sound = ((features - best["mean"]) / best["std"]).astype(np.float32)
            player = GruPlayer(torch, {**best, **GruPlayer.s_Read(torch, values)}, "cpu")
            return player.m_answers(torch.from_numpy(sound)).numpy(), {
                "neurons": None, "links": None}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Share(
        home: StepFolder | None, status: dict[str, Any], size: dict[str, Any]
    ) -> float | None:
        """Return the size as a share of the joined network that is made smaller; None: none is."""
        try:
            if home is None or not status.get("joined") or not size.get("neurons"):
                return None
            joined = home.m_round / TrainingProgram.JOINED / str(status["joined"])
            whole = EvolutionRunFolder(joined).m_read_status().get("facts") or {}
            return max(size[name] / max(1, whole[name]) for name in ("neurons", "links"))
        except (KeyError, TypeError) as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass
