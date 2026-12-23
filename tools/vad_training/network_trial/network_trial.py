"""Scores a hand-edited network on the development scenes, in the background."""

import json
import threading
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_neat_trainer.utils import Formant_Band_Targets
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure


class NetworkTrial:
    """m_start returns at once; m_take gives the result when it is there. One trial at a time."""

    def __init__(self, data_dir: Path) -> None:
        """Bind the folder with the cached features."""
        try:
            self.__m_features: Path = Path(data_dir) / "features" / "features_dev.npz"
            self.__m_thread: threading.Thread | None = None
            self.__m_result: dict[str, Any] | None = None
            self.__m_dev: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize NetworkTrial") from exc
        finally:
            pass

    def m_is_busy(self) -> bool:
        """Return True while a trial is running."""
        try:
            return self.__m_thread is not None and self.__m_thread.is_alive()
        except Exception:
            return False
        finally:
            pass

    def m_start(self, edited: Any, original: Any, run_folder: Path) -> bool:
        """Compare an edited network with the one it came from."""
        try:
            if self.m_is_busy():
                return False
            self.__m_result = None
            self.__m_thread = threading.Thread(
                target=self.__m_work, args=(edited, original, Path(run_folder)), daemon=True
            )
            self.__m_thread.start()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_take(self) -> dict[str, Any] | None:
        """Return {"edited", "original"} scores or {"error"} once, else None."""
        try:
            if self.m_is_busy():
                return None
            result, self.__m_result = self.__m_result, None
            return result
        except Exception:
            return None
        finally:
            pass

    def m_score(self, genomes: list[Any], run_folder: Path) -> list[dict[str, Any]]:
        """Return opening, kinds, noise, resonance, rating and error of each network."""
        try:
            if self.__m_dev is None:
                with np.load(self.__m_features) as stored:
                    targets = Formant_Band_Targets(stored["bands"])
                    self.__m_dev = (stored["features"], stored["labels"], targets)
            features, labels, targets = self.__m_dev
            text = (Path(run_folder) / "best_model.json").read_text(encoding="utf-8")
            network = json.loads(text)[N.KEY_NETWORKS][N.MAIN_NETWORK]
            rating = TrainingRating.s_Load(run_folder)
            evaluator = PopulationEvaluator(
                np.array(network["mean"]), np.array(network["std"]), rating=rating
            )
            if not evaluator.m_compile(genomes):
                raise RuntimeError("the network could not be read")
            losses = evaluator.m_evaluate(features, labels, targets)
            outputs = evaluator.m_outputs(features)
            rows = []
            for index, genome in enumerate(genomes):
                facts = Rating_Measure(outputs[index], labels, targets)
                facts.update(Population_Size(genome))
                rows.append(
                    {"score": rating.s_Opening(facts), "noise": facts["noise"],
                     "kinds": rating.s_DescribeKinds(facts),
                     "resonance": rating.m_resonance(facts),
                     "rating": rating.m_rate(facts),
                     "error": float(losses[index])}
                )
            return rows
        except Exception:
            raise
        finally:
            pass

    def __m_work(self, edited: Any, original: Any, run_folder: Path) -> bool:
        """Background part of m_start."""
        try:
            new, old = self.m_score([edited, original], run_folder)
            self.__m_result = {"edited": new, "original": old}
            return True
        except Exception as exc:
            self.__m_result = {"error": str(exc)}
            return False
        finally:
            pass
