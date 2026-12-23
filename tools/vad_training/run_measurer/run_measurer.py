"""Measures networks again that were trained before a measurement existed."""

import json
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import EvolvedSpeechNetwork, SpeechNetworkWeights
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_neat_trainer.utils import Formant_Band_Targets
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating.utils import Rating_Measure


class RunMeasurer:
    """Without this an old network would lead the ranking only because it was never tested.

    Runs that are under way are left alone: they write their own status.
    """

    NEEDED: frozenset[str] = frozenset({"whisper_apart", "links"})
    ENDED: tuple[str, ...] = ("finished", "stopped", "interrupted", "again", "failed")

    def __init__(self, features: Path) -> None:
        """Bind the folder with the dev scenes; they are read when first needed."""
        try:
            self.__m_features: Path = Path(features)
            self.__m_dev: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None
            self.__m_tried: set[str] = set()
        except Exception as exc:
            raise RuntimeError("Failed to initialize RunMeasurer") from exc
        finally:
            pass

    def m_update(self, rows: list[dict[str, Any]]) -> int:
        """Complete the facts of ended runs; returns how many were measured."""
        try:
            count = 0
            for row in rows:
                facts, folder = row["facts"], str(row["folder"])
                if not facts or facts.keys() >= self.NEEDED or row["state"] not in self.ENDED:
                    self.__m_tried.discard(folder)
                    continue
                if folder in self.__m_tried:
                    continue
                self.__m_tried.add(folder)
                fresh = self.m_measure(Path(folder))
                if fresh:
                    fresh["floor"] = facts.get("floor")
                    link = EvolutionRunFolder(Path(folder))
                    count += int(link.m_write_status(facts=fresh))
            return count
        except Exception:
            return 0
        finally:
            pass

    def m_measure(self, folder: Path) -> dict[str, Any]:
        """Return the facts of a run's best network, or an empty dict."""
        try:
            if self.__m_dev is None:
                data = FormantFeatureStore(self.__m_features).m_get("dev").m_get_data()
                if data is None:
                    return {}
                self.__m_dev = (data[0], data[1], Formant_Band_Targets(data[2]))
            features, labels, targets = self.__m_dev
            gru = folder / "best_model.pt"
            outputs = self.s_AskGru(gru, features) if gru.is_file() else (
                self.s_AskEvolved(folder, features)
            )
            size = {"neurons": None, "links": None} if gru.is_file() else self.s_Size(folder)
            return {**Rating_Measure(outputs, labels, targets), **size}
        except Exception as exc:
            print(f"{folder.name} could not be measured: {exc}", flush=True)
            return {}
        finally:
            pass

    @staticmethod
    def s_AskGru(path: Path, features: np.ndarray) -> np.ndarray:
        """Return the outputs of a stored GRU; on the processor, the card is busy training."""
        try:
            from tools.vad_training.formant_gradient_trainer.utils import Formant_Teacher_Answers

            torch = TorchModuleHost().m_require("torch")
            stored = torch.load(path, weights_only=False, map_location="cpu")  # our own file
            standard = ((features - stored["mean"]) / stored["std"]).astype(np.float32)
            return Formant_Teacher_Answers(torch, str(path), torch.from_numpy(standard)).numpy()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Size(folder: Path) -> dict[str, Any]:
        """Return the neurons and connections of a stored NEAT or HYBRID network."""
        try:
            genome = EvolutionRunFolder(folder).m_read_genome()
            if genome is not None:
                return dict(Population_Size(genome))
            document = json.loads((folder / "best_model.json").read_text(encoding="utf-8"))
            network = document[N.KEY_NETWORKS][N.MAIN_NETWORK]
            weights = SpeechNetworkWeights.s_FromDict(network).m_get_data()
            if weights is None:
                raise ValueError("no usable network was stored")
            hidden = int(weights.m_layers.shape[0]) - N.OUTPUT_COUNT
            return {"neurons": hidden, "links": int(np.count_nonzero(weights.m_weights))}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_AskEvolved(folder: Path, features: np.ndarray) -> np.ndarray:
        """Return the outputs of a stored NEAT or HYBRID network."""
        try:
            from tools.vad_training.population_evaluator import PopulationEvaluator

            document = json.loads((folder / "best_model.json").read_text(encoding="utf-8"))
            network = document[N.KEY_NETWORKS][N.MAIN_NETWORK]
            judge = PopulationEvaluator(
                np.array(network["mean"]), np.array(network["std"]), device="cpu"
            )
            genome = EvolutionRunFolder(folder).m_read_genome()
            if genome is not None and judge.m_compile([genome]):
                return judge.m_outputs(features)[0]
            weights = SpeechNetworkWeights.s_FromDict(network).m_get_data()
            if weights is None:
                raise ValueError("no usable network was stored")
            app = EvolvedSpeechNetwork(weights)  # early runs kept only the app's model: slower
            outputs = np.zeros((*features.shape[:2], N.OUTPUT_COUNT))
            for scene, sound in enumerate(features):
                app.m_reset()
                for hop, bands in enumerate(sound):
                    app.m_step_into(bands, outputs[scene, hop])
            return outputs
        except Exception:
            raise
        finally:
            pass
