"""Judges the networks that a stopped training has kept, when its evaluation was changed."""

import pickle
import time
from pathlib import Path
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer.utils import (
    Formant_Losses,
    Formant_Store_Evolved,
)
from tools.vad_training.formant_neat_trainer.utils import Formant_Restore
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.hybrid_breeder.utils import Hybrid_Gap
from tools.vad_training.hybrid_trainer import HybridTrainer
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.population_save import PopulationSave
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Average_Voice, Rating_Measure


class KeptWinners:
    """For NEAT and HYBRID. The population is not touched: every generation is judged anew.

    What compares with earlier numbers is renewed: the front runner, the lowest error of HYBRID,
    and how long the species of NEAT have not improved.
    """

    AT_ONCE: int = 8  # networks on the card together

    def __init__(self, store: FormantFeatureStore, folder: Path) -> None:
        """Bind the scenes and the folder of the training."""
        try:
            self.__m_store: FormantFeatureStore = store
            self.__m_folder: Path = Path(folder)
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(self.__m_folder)
        except Exception as exc:
            raise RuntimeError("Failed to initialize KeptWinners") from exc
        finally:
            pass

    def m_judge(self, rule: TrainingRating) -> int:
        """Make the best kept network by this rule the front runner; returns how many were judged.

        A failure is told and costs nothing: the training goes on with the front runner it has.
        """
        try:
            files = sorted((self.__m_folder / EvolutionRunFolder.WINNERS).glob("*.pkl"))
            kept = [self.__m_link.m_read_genome(), *(
                self.__m_link.m_read_file(path.relative_to(self.__m_folder).as_posix())
                for path in files
            )]
            networks = [genome for genome in kept if genome is not None]
            if networks:
                self.__m_choose(networks, rule)
                self.__m_forget()
            return len(networks)
        except Exception as exc:
            AppLog.s_Failed(exc, "the kept networks were not judged again")
            return 0
        finally:
            pass

    def __m_choose(self, networks: list[Any], rule: TrainingRating) -> bool:
        """Judge them on the dev scenes and store the best one."""
        try:
            torch = TorchModuleHost().m_require("torch")
            data = FormantTensorData(self.__m_store, torch, near=False)
            dev, train = data.m_get("dev"), data.m_get("train")[2].cpu().numpy()
            labels, targets = (part.cpu().numpy() for part in dev[1:])
            rule.m_floor = Rating_Average_Voice(train, labels, targets)
            governor, judged = GpuGovernor(), []
            for first in range(0, len(networks), self.AT_ONCE):
                began, group = time.perf_counter(), networks[first : first + self.AT_ONCE]
                network = EvolvedTorchNetwork(
                    torch, group, NetworkShape.s_Inputs(), dev[0].device)
                with torch.no_grad():
                    answers = network.m_forward(dev[0].float())
                    errors = Formant_Losses(torch, rule, answers, dev[1], dev[2], True).tolist()
                sizes = network.m_get_sizes()
                errors = [error + rule.m_size_cut(**size) if np.isfinite(error) else 1e9
                          for error, size in zip(errors, sizes, strict=True)]
                losses = Hybrid_Gap(rule, sizes, answers, dev, errors)
                for genome, loss, outputs in zip(group, losses, answers, strict=True):
                    facts = Rating_Measure(outputs.cpu().numpy(), labels, targets, rule)
                    facts.update(Population_Size(genome), floor=rule.m_floor)
                    judged.append((rule.m_worth(facts), -loss, genome, facts))
                if dev[0].device.type == "cuda":
                    governor.m_rest(time.perf_counter() - began)
            _, loss, genome, facts = max(judged, key=lambda one: one[:2])
            note = {"dev_loss": round(-loss, 4), "dev_auc": TrainingRating.s_Opening(facts),
                    "hidden_layers": LayerDepthBuilder.s_Depth(genome), "kind": "hybrid"}
            Formant_Store_Evolved(self.__m_folder, genome, data.m_scale, -loss, note)
            self.__m_link.m_write_status(facts=facts)
            print(f"{len(judged)} kept networks judged again, the best has "
                  f"{rule.m_rate(facts):.4f}",
                  flush=True)
            return self.__m_hand_over(-loss, genome)
        except Exception:
            raise
        finally:
            pass

    def __m_hand_over(self, loss: float, genome: Any) -> bool:
        """Tell a stopped HYBRID its new front runner."""
        try:
            path = self.__m_folder / HybridTrainer.POPULATION
            if not path.is_file():
                return False
            state = pickle.loads(EvolutionRunFolder.s_Read(path))  # our own file
            state.update(best=(loss, genome), lowest=loss)
            return EvolutionRunFolder.s_Write(path, pickle.dumps(state)).is_file()
        except Exception:
            raise
        finally:
            pass

    def __m_forget(self) -> bool:
        """Let the species of a stopped NEAT begin again: their earlier values were others."""
        try:
            newest = self.__m_link.m_find_checkpoint()
            if not newest:
                return False
            neat = TorchModuleHost().m_require("neat")
            population = Formant_Restore(neat.Checkpointer.restore_checkpoint, Path(newest))
            for species in population.species.species.values():
                species.fitness_history = []
                species.last_improved = population.generation
            return PopulationSave.s_Keep(population, self.__m_folder) >= 0
        except Exception:
            raise
        finally:
            pass
