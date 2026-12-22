"""HYBRID finds its number of hidden layers: same behaviour at first, fair stages, best one kept."""

import copy
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import EvolvedSpeechNetwork, SpeechNetworkWeights
from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.enums import FormantModelKind
from tools.vad_training.evolution_overview_tab.utils import Overview_Layer_Search
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.layer_search import LayerSearch
from tools.vad_training.training_settings import TrainingSettings

neat = pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestLayerSearch:
    """The versions, the network that trains them side by side, and the whole run."""

    @staticmethod
    def c_Genome(folder: Path) -> Any:
        """A small evolved network with hidden neurons and memory."""
        try:
            Problem.c_Genome(folder)
            return EvolutionRunFolder(folder).m_read_file(EvolutionRunFolder.FRONT_RUNNER)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_App(genome: Any, sound: np.ndarray) -> np.ndarray:
        """Return what the app computes for one scene."""
        try:
            from tools.vad_training.population_evaluator.utils import Population_Genome_Weights

            weights = Population_Genome_Weights(genome, np.zeros(16), np.ones(16), 11)
            again = SpeechNetworkWeights.s_FromDict(weights.m_to_dict()).m_get_data()
            assert again is not None
            network, rows, out = EvolvedSpeechNetwork(again), [], np.zeros(11)
            for hop in sound:
                assert network.m_step_into(hop, out)
                rows.append(out.copy())
            return np.array(rows)
        except Exception:
            raise
        finally:
            pass

    def test_versions_run_like_the_app(self, tmp_path: Path) -> None:
        """Deeper versions behave nearly the same; training and app agree, also after dropping."""
        try:
            from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
            from tools.vad_training.layer_depth_builder import LayerDepthBuilder

            genome = self.c_Genome(tmp_path)
            now = LayerDepthBuilder.s_Depth(genome)
            versions = LayerDepthBuilder(5, 0).m_versions(genome, 1, 8)
            assert list(versions) == list(range(1, 9))
            assert all(LayerDepthBuilder.s_Depth(v) == depth for depth, v in versions.items())
            sound = np.random.default_rng(1).normal(0.0, 1.0, (60, 16))
            original = self.c_App(genome, sound)
            assert np.allclose(self.c_App(versions[now], sound), original)
            assert np.abs(self.c_App(versions[8], sound) - original).max() < 0.4

            network = EvolvedTorchNetwork(torch, list(versions.values()), 16, "cpu")
            optimiser = torch.optim.AdamW(network.m_get_parameters(), lr=0.02)
            heard = torch.from_numpy(sound.astype(np.float32))[None]
            for _ in range(3):
                optimiser.zero_grad()
                network.m_forward(heard)[:, :, 20:].pow(2).mean().backward()
                assert network.m_clip_gradients()
                optimiser.step()
                assert network.m_keep_limits()
            before = network.m_forward(heard).detach()
            for index in range(8):
                app = self.c_App(network.m_genome(index), sound)
                assert np.allclose(app, before[index, 0].numpy(), atol=1e-4)
            assert network.m_keep([0, 2], optimiser) and network.m_get_count() == 2
            assert torch.allclose(network.m_forward(heard), before[[0, 2]], atol=1e-5)
            network.m_forward(heard).pow(2).mean().backward()
            optimiser.step()
            assert not torch.allclose(network.m_forward(heard), before[[0, 2]], atol=1e-5)
        except Exception:
            raise
        finally:
            pass

    def test_plan_survives_breeding_and_editing(self, tmp_path: Path) -> None:
        """Children, further neurons and hand-made layers keep the number of layers sensible."""
        try:
            from tools.vad_training.genome_editor import GenomeEditor
            from tools.vad_training.guided_reproduction import GuidedReproduction
            from tools.vad_training.layer_depth_builder import LayerDepthBuilder

            deep = LayerDepthBuilder(3, 0).m_build(self.c_Genome(tmp_path), 6)
            other, child = copy.deepcopy(deep), type(deep)(7)
            deep.fitness, other.fitness, other.layer_plan = 2.0, 1.0, {}
            settings = neat.Config(
                type(deep), GuidedReproduction, neat.DefaultSpeciesSet,
                neat.DefaultStagnation, str(tmp_path / "neat.cfg"),
            ).genome_config
            child.configure_crossover(other, deep, settings)
            assert LayerDepthBuilder.s_Depth(child) == 6
            editor = GenomeEditor(deep)
            for place in (-1, 2):
                assert editor.m_add_layer(place, 2).m_is_ok()
            assert LayerDepthBuilder.s_Depth(editor.m_get_genome()) == 8
            assert LayerDepthBuilder.s_Depth(deep) == 6, "the original stays"
        except Exception:
            raise
        finally:
            pass

    def test_stages(self) -> None:
        """Half stays after each part of the time; the last one is the answer."""
        try:
            search = LayerSearch([1, 2, 3, 4, 5], 0.6)
            assert search.m_note([5.0, 4.0, 1.0, 2.0, 3.0]) and search.m_drop(0.1) == []
            assert search.m_drop(0.2) == [2, 3, 4]
            search.m_note([3.0, 1.0, 2.0])
            assert search.m_drop(0.4) == [1, 2]
            search.m_note([2.0, 1.0])
            text = Overview_Layer_Search({"layer_search": search.m_table()})
            assert text[0].endswith("still in: 4, 5")
            assert search.m_drop(0.61) == [1] and not search.m_is_open()
            assert [entry["layers"] for entry in search.m_table() if entry["active"]] == [5]
            assert search.m_drop(0.9) == [] and Overview_Layer_Search({}) == []
            plan = TrainingSettings("hybrid")
            assert (plan.m_get("layers_min"), plan.m_get("layers_max")) == (1, 8)
            with pytest.raises(ValueError):
                plan.m_change({"layers_min": 5, "layers_max": 3})
        except Exception:
            raise
        finally:
            pass

    def test_whole_run(self, tmp_path: Path) -> None:
        """A HYBRID run ends with one allowed number of layers and a usable model."""
        try:
            from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
            from tools.vad_training.layer_depth_builder import LayerDepthBuilder

            store, run = Problem.c_Cache(tmp_path), tmp_path / "run"
            plan = TrainingSettings("hybrid")
            plan.m_change({"steps": 60, "check_every": 5, "layers_min": 2, "layers_max": 5,
                           "layer_neurons": 3, "search_share": 50, "learning_rate": 0.02})
            plan.m_save(run)
            trainer = FormantGradientTrainer(store, run)
            result = trainer.m_train(FormantModelKind.HYBRID, 0, Problem.c_Genome(tmp_path))
            assert result.m_is_ok(), result.m_get_message()
            history, link = trainer.m_get_history(), EvolutionRunFolder(run)
            assert history[-1]["best_dev_loss"] < history[0]["dev_loss"]
            table = link.m_read_status()["layer_search"]
            assert [entry["layers"] for entry in table] == [2, 3, 4, 5]
            assert sum(entry["active"] for entry in table) == 1
            best = link.m_read_file(EvolutionRunFolder.FRONT_RUNNER)
            assert 2 <= LayerDepthBuilder.s_Depth(best) <= 5
        except Exception:
            raise
        finally:
            pass
