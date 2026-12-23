"""FP1-T-05: the batched GPU scorer gives what the app's network gives (needs torch and neat)."""

import random
from pathlib import Path

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import EvolvedSpeechNetwork
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_neat_trainer.utils import Formant_Write_Settings
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import (
    Population_Genome_Weights,
    Population_Node_Layers,
    Population_Size,
)
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import BAND_STRIDE, Rating_Band_Loss

neat = pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestPopulationEvaluator:
    """Training scores must describe the network that ships."""

    @staticmethod
    def c_Genomes(folder: Path, count: int, gates: float = 0.0) -> list:
        """Random genomes with hidden layers, recurrent links and switched-off links."""
        try:
            from tools.vad_training.formant_genome import FormantGenome
            from tools.vad_training.guided_reproduction import GuidedReproduction

            random.seed(3)
            settings = Formant_Write_Settings(folder / "neat.cfg", count)
            config = neat.Config(
                FormantGenome,
                GuidedReproduction,
                neat.DefaultSpeciesSet,
                neat.DefaultStagnation,
                str(settings),
            )
            config.genome_config.gate_add_prob = gates
            genomes = list(neat.Population(config).population.values())
            for index, genome in enumerate(genomes):
                for _ in range(index):
                    genome.mutate(config.genome_config)
            return genomes
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("gates", [0.0, 0.6])
    @pytest.mark.parametrize("device", ["cpu", "cuda"])
    def test_batch_equals_single_network(self, tmp_path: Path, device: str, gates: float) -> None:
        """Every output of every genome at every hop matches EvolvedSpeechNetwork, also trained."""
        try:
            if device == "cuda" and not torch.cuda.is_available():
                pytest.skip("no GPU")
            genomes = self.c_Genomes(tmp_path, 24, gates)
            gated = [set.union(*GeneGates.s_Neurons(genome)) for genome in genomes]
            assert (sum(map(bool, gated)) > 8) == bool(gates)
            layers = [Population_Node_Layers(g, N.OUTPUT_COUNT) for g in genomes]
            assert max(max(found.values()) for found in layers) >= 2
            rng = np.random.default_rng(1)
            inputs, outputs = N.INPUT_COUNT, N.OUTPUT_COUNT
            features = rng.standard_normal((3, 60, inputs))
            mean, std = rng.standard_normal(inputs), 0.5 + rng.random(inputs)
            evaluator = PopulationEvaluator(mean, std, device)
            assert evaluator.m_compile(genomes)
            batched = evaluator.m_outputs(features)
            trained = EvolvedTorchNetwork(torch, genomes, inputs, device)
            sound = torch.from_numpy(((features - mean) / std).astype(np.float32)).to(device)
            with torch.no_grad():
                same = trained.m_forward(sound).cpu().numpy()
            np.testing.assert_allclose(same, batched, atol=2e-5)
            for index, genome in enumerate(genomes):
                again = trained.m_genome(index)
                for key, link in genome.connections.items():
                    strengths = (link.weight, *GeneGates.s_Of(link))
                    copied = (again.connections[key].weight,
                              *GeneGates.s_Of(again.connections[key]))
                    assert copied == pytest.approx(strengths, abs=1e-6)
            out = np.zeros(outputs)
            for index, genome in enumerate(genomes):
                weights = Population_Genome_Weights(genome, mean, std, outputs)
                network = EvolvedSpeechNetwork(weights)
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
            for key in range(100, 100 + K.MAX_NEURONS):
                genomes[1].nodes[key] = genomes[1].nodes[0]
            evaluator = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu")
            assert evaluator.m_compile(genomes)
            labels = np.zeros((2, 40), dtype=bool)
            labels[0, 30:] = True
            bands = np.full((2, 10), np.nan)
            losses = evaluator.m_evaluate(np.zeros((2, 40, 16)), labels, bands)
            worst = max(losses[0], losses[2])
            assert losses[1] == pytest.approx(worst + PopulationEvaluator.INVALID_MARGIN)
        except Exception:
            raise
        finally:
            pass

    def test_unlabelled_formant_is_left_out(self, tmp_path: Path) -> None:
        """A scene without a label for one formant still trains the others and the activation."""
        try:
            genomes = self.c_Genomes(tmp_path, 4)
            rating = TrainingRating()
            # without bands it would be a whisper
            rating.m_from_dict({"accept_whisper": 1.0, "whisper_power": 0.0})
            evaluator = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu", rating)
            assert evaluator.m_compile(genomes)
            features = np.random.default_rng(2).standard_normal((2, 60, 16))
            labels = np.zeros((2, 60), dtype=bool)
            labels[0, 30:] = True
            none, all_known = np.full((2, 10), np.nan), np.full((2, 10), 0.5)
            partly = all_known.copy()
            partly[:, 8:] = np.nan
            activation = evaluator.m_evaluate(features, labels, none)
            outputs = evaluator.m_outputs(features)[:, 0, 30:, 1:]
            for bands, columns in ((all_known, 10), (partly, 8)):
                extra = evaluator.m_evaluate(features, labels, bands) - activation
                wanted = np.full((1, 1, 10), 0.5)
                loss = Rating_Band_Loss(np, TrainingRating(), outputs[:, ::BAND_STRIDE], wanted)
                expected = loss[:, :, : columns // 2].mean(axis=(1, 2)) / 5.0
                np.testing.assert_allclose(extra, expected, rtol=1e-3)
        except Exception:
            raise
        finally:
            pass

    def test_always_open_loses_against_telling_apart(self, tmp_path: Path) -> None:
        """Noise costs by the time it is let through; being always open earns no reward."""
        try:
            from tools.vad_training.formant_gradient_trainer.utils import Formant_Losses

            labels = np.zeros((8, 100), dtype=bool)
            labels[:4, 40:80] = True
            bands = np.zeros((8, 10), dtype=np.float32)
            bands[2:4] = np.nan  # whispered
            truth, wanted = torch.from_numpy(labels), torch.from_numpy(bands)

            def Loss(noise_open: float, whisper: float, hard: bool, **values: float) -> float:
                """Error of a network open for a share of all noise, with one whisper answer."""
                answers = np.full((1, 8, 100, 11), 0.0, dtype=np.float32)
                answers[..., 0] = np.where(labels, 0.2, -0.2)
                answers[0, 2:4, 40:80, 0] = whisper
                answers[0, 4:, 100 - round(75 * noise_open) :, 0] = 0.2
                rating = TrainingRating()
                rating.m_from_dict(values)
                found = Formant_Losses(
                    torch, rating, torch.from_numpy(answers), truth, wanted, hard
                )
                return float(found[0])

            for hard in (True, False):
                costs = [Loss(share, 0.2, hard) for share in (0.1, 0.4, 0.7, 1.0)]
                assert costs == sorted(costs), "every further moment costs"
                free = [
                    Loss(share, 0.2, hard, open_time_penalty=0.0) for share in (0.4, 1.0)
                ]
                assert costs[3] - costs[1] > 2.0 * (free[1] - free[0])
                assert Loss(1.0, 0.2, hard) > Loss(0.1, -0.02, hard, survive_whisper=1.0)
            fair = {"survive_whisper": 1.0, "accept_whisper": 1.0, "speech_power": 1.0}
            gains = [
                Loss(0.1, -0.2, True, whisper_power=power, **fair)
                - Loss(0.1, 0.2, True, whisper_power=power, **fair) for power in (0.0, 8.0)
            ]
            assert gains[1] > gains[0], "telling whispers from noise is rewarded"
            judge = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu")
            genomes = self.c_Genomes(tmp_path, 6)
            assert judge.m_compile(genomes)
            features = np.random.default_rng(5).normal(size=(8, 100, 16)).astype(np.float32)
            answers = torch.from_numpy(judge.m_outputs(features))
            same = Formant_Losses(torch, TrainingRating(), answers, truth, wanted, True).numpy()
            cuts = [TrainingRating().m_size_cut(**Population_Size(one)) for one in genomes]
            assert judge.m_evaluate(features, labels, bands) == pytest.approx(
                same + np.array(cuts), abs=1e-4
            )
        except Exception:
            raise
        finally:
            pass
