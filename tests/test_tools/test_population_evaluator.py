"""FP1-T-05: the batched GPU scorer gives what the app's network gives (needs torch and neat)."""

import random
from pathlib import Path

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import EvolvedSpeechNetwork
from tools.vad_training.formant_neat_trainer.utils import Formant_Write_Settings
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import (
    Population_Genome_Weights,
    Population_Node_Layers,
)

neat = pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestPopulationEvaluator:
    """Training scores must describe the network that ships."""

    @staticmethod
    def c_Genomes(folder: Path, count: int) -> list:
        """Random genomes with hidden layers, recurrent links and switched-off links."""
        try:
            random.seed(3)
            settings = Formant_Write_Settings(folder / "neat.cfg", count)
            config = neat.Config(
                neat.DefaultGenome,
                neat.DefaultReproduction,
                neat.DefaultSpeciesSet,
                neat.DefaultStagnation,
                str(settings),
            )
            genomes = list(neat.Population(config).population.values())
            for index, genome in enumerate(genomes):
                for _ in range(index):
                    genome.mutate(config.genome_config)
            return genomes
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("device", ["cpu", "cuda"])
    def test_batch_equals_single_network(self, tmp_path: Path, device: str) -> None:
        """Every output of every genome at every hop matches EvolvedSpeechNetwork."""
        try:
            if device == "cuda" and not torch.cuda.is_available():
                pytest.skip("no GPU")
            genomes = self.c_Genomes(tmp_path, 24)
            assert max(max(Population_Node_Layers(g, 7).values()) for g in genomes) >= 2
            rng = np.random.default_rng(1)
            features = rng.standard_normal((3, 60, 12))
            mean, std = rng.standard_normal(12), 0.5 + rng.random(12)
            evaluator = PopulationEvaluator(mean, std, device)
            assert evaluator.m_compile(genomes)
            batched = evaluator.m_outputs(features)
            out = np.zeros(7)
            for index, genome in enumerate(genomes):
                network = EvolvedSpeechNetwork(Population_Genome_Weights(genome, mean, std, 7))
                for scene in range(features.shape[0]):
                    network.m_reset()
                    for hop in range(features.shape[1]):
                        assert network.m_step_into(features[scene, hop], out)
                        np.testing.assert_allclose(batched[index, scene, hop], out, atol=1e-5)
        except Exception:
            raise
        finally:
            pass

    def test_oversized_genome_scores_just_below_the_worst(self, tmp_path: Path) -> None:
        """A network the app would refuse cannot win."""
        try:
            genomes = self.c_Genomes(tmp_path, 3)
            for key in range(100, 170):
                genomes[1].nodes[key] = genomes[1].nodes[0]
            evaluator = PopulationEvaluator(np.zeros(12), np.ones(12), "cpu")
            assert evaluator.m_compile(genomes)
            labels = np.zeros((2, 40), dtype=bool)
            labels[0, 30:] = True
            bands = np.full((2, 6), np.nan)
            losses = evaluator.m_evaluate(np.zeros((2, 40, 12)), labels, bands)
            worst = max(losses[0], losses[2])
            assert losses[1] == pytest.approx(worst + PopulationEvaluator.INVALID_MARGIN)
        except Exception:
            raise
        finally:
            pass
