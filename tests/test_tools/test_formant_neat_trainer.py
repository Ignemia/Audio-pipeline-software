"""FP1-T-06: evolution learns, writes a model the app loads and resumes (needs torch and neat)."""

import json
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from src.dsp_nodes.formant_vad import SpeechNetworkWeights
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.population_evaluator import PopulationEvaluator

pytest.importorskip("neat")
pytest.importorskip("torch")


class TestFormantNeatTrainer:
    """A tiny problem: speech hops have louder middle bands."""

    @staticmethod
    def c_Cache(folder: Path) -> FormantFeatureStore:
        """Write train and dev caches directly, without mixing audio."""
        try:
            rng = np.random.default_rng(0)
            for split, scenes in (("train", 24), ("dev", 12)):
                features = rng.normal(-6.0, 0.3, (scenes, 120, 16))
                labels = np.zeros((scenes, 120), dtype=bool)
                for scene in range(0, scenes, 2):
                    labels[scene, 50:100] = True
                features[labels] += np.r_[np.zeros(4), np.full(12, 3.0)]
                voice = [[300.0, 400.0], [900.0, 900.0], [2000.0, 800.0]]
                voice += [[3200.0, 800.0], [4200.0, 900.0]]
                bands = np.tile(voice, (scenes, 1, 1))
                np.savez(
                    folder / f"features_{split}.npz",
                    features=features,
                    labels=labels,
                    bands=bands,
                )
            return FormantFeatureStore(folder, workers=1)
        except Exception:
            raise
        finally:
            pass

    def test_smoke_evolution_improves(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The loss falls, the model file is valid and a checkpoint continues the count."""
        try:
            monkeypatch.setattr(K, "CHECKPOINT_EVERY", 1)
            store, run = self.c_Cache(tmp_path), tmp_path / "run"
            trainer = FormantNeatTrainer(store, run, population=80, generations=8)
            result = trainer.m_evolve(seed=0)
            assert result.m_is_ok(), result.m_get_message()
            history = trainer.m_get_history()
            assert len(history) == 8
            assert history[-1]["best_dev_loss"] < history[0]["best_dev_loss"]
            document = json.loads((run / FormantNeatTrainer.BEST_MODEL).read_text("utf-8"))
            raw = document[N.KEY_NETWORKS][N.MAIN_NETWORK]
            assert SpeechNetworkWeights.s_FromDict(raw).m_is_ok()
            saved = sorted(run.glob("checkpoint-*"), key=lambda path: int(path.name[11:]))
            resumed = FormantNeatTrainer(
                store, run, population=80, generations=2, checkpoint=str(saved[-1])
            )
            assert resumed.m_evolve(seed=0).m_is_ok()
            first = resumed.m_get_history()[0]
            assert first["generation"] >= history[-1]["generation"]
            assert first["best_dev_loss"] <= history[-1]["best_dev_loss"]
            again = FormantNeatTrainer(store, run, population=80, generations=1)
            assert again.m_evolve(seed=0).m_is_err(), "a finished run must not be overwritten"
        except Exception:
            raise
        finally:
            pass

    def test_interrupted_run_keeps_its_best_model(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A failure in a later generation leaves the model of the earlier ones on disk."""
        try:
            store, run = self.c_Cache(tmp_path), tmp_path / "run"
            original, calls = PopulationEvaluator.m_evaluate, []

            def Failing_Evaluate(evaluator: PopulationEvaluator, *batch: np.ndarray) -> np.ndarray:
                calls.append(1)
                if len(calls) > 4:  # two calls per generation
                    raise RuntimeError("GPU lost")
                return original(evaluator, *batch)

            monkeypatch.setattr(PopulationEvaluator, "m_evaluate", Failing_Evaluate)
            trainer = FormantNeatTrainer(store, run, population=80, generations=8)
            assert trainer.m_evolve(seed=0).m_is_err()
            document = json.loads((run / FormantNeatTrainer.BEST_MODEL).read_text("utf-8"))
            raw = document[N.KEY_NETWORKS][N.MAIN_NETWORK]
            assert SpeechNetworkWeights.s_FromDict(raw).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_pause_child_and_stop_commands(self, tmp_path: Path) -> None:
        """FP1-T-16: pause holds between generations, a child marks the run, stop loses nothing."""
        try:
            store, run = self.c_Cache(tmp_path), tmp_path / "run"
            link = EvolutionRunFolder(run)

            def Wait_For(state: str, generation: int = 0) -> dict:
                """Wait until the trainer reports a state."""
                for _ in range(600):
                    status = link.m_read_status()
                    if status.get("state") == state and status.get("generation", 0) >= generation:
                        return status
                    time.sleep(0.05)
                raise AssertionError(f"never {state}: {link.m_read_status()}")

            trainer = FormantNeatTrainer(store, run, population=80, generations=10_000)
            thread = threading.Thread(target=trainer.m_evolve, args=(0,), daemon=True)
            thread.start()
            Wait_For("running", 3)
            link.m_send_command(link.PAUSE)
            held = Wait_For("paused")["generation"]
            time.sleep(1.2)
            assert link.m_read_status()["generation"] == held
            design = link.m_read_genome()
            assert design is not None and link.m_read_genome(1) is not None
            link.m_send_command(link.CHILD, ManualChildRequest(design, design.key))
            link.m_send_command(link.RESUME)
            assert Wait_For("running", held + 2)["kind"] == "guided"
            link.m_send_command(link.STOP)
            thread.join(30)
            stopped = Wait_For("stopped")
            assert link.m_find_checkpoint().endswith(f"checkpoint-{stopped['generation']}")
            again = FormantNeatTrainer(
                store, run, population=80, generations=1, checkpoint=link.m_find_checkpoint()
            )
            assert again.m_evolve(0).m_is_ok()
            assert again.m_get_history()[0]["generation"] == stopped["generation"]
            assert link.m_read_status()["kind"] == "guided", "the checkpoint remembers it"
        except Exception:
            raise
        finally:
            pass
