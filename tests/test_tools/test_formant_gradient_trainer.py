"""The gradient trainer learns, and a tuned evolved network runs the same in the app (HYBRID)."""

import pickle
import random
from pathlib import Path

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import EvolvedSpeechNetwork, SpeechNetworkWeights
from tools.vad_training.enums import FormantModelKind
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
from tools.vad_training.formant_neat_trainer.utils import Formant_Write_Settings
from tools.vad_training.training_settings import TrainingSettings

neat = pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestFormantGradientTrainer:
    """The same tiny problem the NEAT trainer learns."""

    @staticmethod
    def c_Cache(folder: Path) -> FormantFeatureStore:
        """Speech hops have louder middle and upper bands."""
        try:
            rng = np.random.default_rng(0)
            for split, scenes in (("train", 24), ("dev", 12)):
                features = rng.normal(-6.0, 0.3, (scenes, 120, 16)).astype(np.float32)
                labels = np.zeros((scenes, 120), dtype=bool)
                for scene in range(0, scenes, 2):
                    labels[scene, 50:100] = True
                features[labels] += np.r_[np.zeros(4), np.full(12, 3.0)].astype(np.float32)
                voice = [[300.0, 400.0], [900.0, 900.0], [2000.0, 800.0]]
                voice += [[3200.0, 800.0], [4200.0, 900.0]]
                np.savez(
                    folder / f"features_{split}.npz",
                    features=features,
                    labels=labels,
                    bands=np.tile(voice, (scenes, 1, 1)),
                )
            return FormantFeatureStore(folder, workers=1)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Genome(folder: Path) -> str:
        """Save one random network with hidden nodes and recurrent links."""
        try:
            from tools.vad_training.formant_genome import FormantGenome
            from tools.vad_training.guided_reproduction import GuidedReproduction

            random.seed(4)
            config = neat.Config(
                FormantGenome,
                GuidedReproduction,
                neat.DefaultSpeciesSet,
                neat.DefaultStagnation,
                str(Formant_Write_Settings(folder / "neat.cfg", 8)),
            )
            genome = next(iter(neat.Population(config).population.values()))
            for _ in range(30):
                genome.mutate(config.genome_config)
            path = folder / "front_runner.pkl"
            path.write_bytes(pickle.dumps((1.0, genome)))
            return str(path)
        except Exception:
            raise
        finally:
            pass

    def test_gru_goes_back_after_a_setback(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """It breaks, returns to a good version, goes on, and the best one stays on disk."""
        try:
            store, run = self.c_Cache(tmp_path), tmp_path / "run"
            settings = TrainingSettings("gru")
            settings.m_change({"steps": 300, "check_every": 5, "learning_rate": 0.3, "units": 8,
                               "layers": 1, "setback": 1, "setback_checks": 2})
            settings.m_save(run)
            trainer = FormantGradientTrainer(store, run)
            result = trainer.m_train(FormantModelKind.GRU, 0)
            assert result.m_is_ok(), result.m_get_message()
            history = trainer.m_get_history()
            assert "setback 2: back to an earlier version" in capsys.readouterr().out
            assert history[-1]["step"] == 300, "it never ends early"
            assert history[-1]["best_dev_loss"] == min(line["dev_loss"] for line in history)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("kind", [FormantModelKind.GRU, FormantModelKind.HYBRID])
    def test_learns_and_saves(
        self, tmp_path: Path, kind: FormantModelKind
    ) -> None:
        """The dev loss falls and the best model is on disk."""
        try:
            store, run = self.c_Cache(tmp_path), tmp_path / "run"
            genome = self.c_Genome(tmp_path) if kind == FormantModelKind.HYBRID else ""
            settings = TrainingSettings("gru" if kind == FormantModelKind.GRU else "translation")
            settings.m_change({"steps": 200, "check_every": 40, "learning_rate": 0.05})
            if kind == FormantModelKind.GRU:
                settings.m_change({"minutes": 0})  # the steps alone end it
            settings.m_save(run)
            trainer = FormantGradientTrainer(store, run)
            result = trainer.m_train(kind, 0, genome)
            assert result.m_is_ok(), result.m_get_message()
            history = trainer.m_get_history()
            assert history[-1]["best_dev_loss"] < history[0]["best_dev_loss"]
            saved = Path(str(result.m_get_data()))
            assert saved.is_file()
            if kind == FormantModelKind.HYBRID:
                raw = __import__("json").loads(saved.read_text("utf-8"))["networks"]["main"]
                weights = SpeechNetworkWeights.s_FromDict(raw).m_get_data()
                assert weights is not None
                network = EvolvedSpeechNetwork(weights)
                data = np.load(tmp_path / "features_dev.npz")
                auc, out = [], np.zeros(11)
                for scene in (0, 1):
                    network.m_reset()
                    for hop in range(120):
                        assert network.m_step_into(data["features"][scene, hop], out)
                        auc.append((out[0], bool(data["labels"][scene, hop])))
                speech = np.mean([value for value, truth in auc if truth])
                other = np.mean([value for value, truth in auc if not truth])
                assert speech > other
            again = FormantGradientTrainer(store, run, steps=10).m_train(kind, 0, genome)
            assert again.m_is_err(), "a finished run must not be overwritten"
        except Exception:
            raise
        finally:
            pass
