"""FP1-T-05: the batched GPU scorer gives what the app's network gives (needs torch and neat)."""

import copy
import random
from pathlib import Path

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import EvolvedSpeechNetwork
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_neat_trainer.utils import (
    Formant_Deal,
    Formant_Errors,
    Formant_Write_Settings,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.generation_leader import GenerationLeader
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import (
    Population_Genome_Weights,
    Population_Node_Layers,
    Population_Outliers,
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

    def test_bands_only_help_and_unlabelled_formants_are_left_out(self, tmp_path: Path) -> None:
        """Good bands lower the error, bad ones never raise it; a missing label counts nothing."""
        try:
            genomes = self.c_Genomes(tmp_path, 4)
            rating = TrainingRating()
            rating.m_from_dict({"resonance_bonus": 0.2})
            evaluator = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu", rating)
            assert evaluator.m_compile(genomes)
            features = np.random.default_rng(2).standard_normal((2, 1, 16)).repeat(60, axis=1)
            labels = np.zeros((2, 60), dtype=np.int8)
            labels[0, 30:] = 1
            outputs = evaluator.m_outputs(features)[:, 0, 30::BAND_STRIDE, N.BAND_FIRST :]
            own = outputs[0].mean(axis=0)  # what the first network says is right
            without = evaluator.m_evaluate(features, labels, np.full((2, 10), np.nan))
            for columns in (10, 8):
                bands = np.full((2, 10), np.nan)
                bands[0, :columns] = own[:columns]
                gain = without - evaluator.m_evaluate(features, labels, bands)
                loss = Rating_Band_Loss(np, rating, outputs, np.nan_to_num(bands[:1])[:, None])
                mean = loss[:, :, : columns // 2].mean(axis=(1, 2))
                better = np.clip(2.0 * (np.exp(-mean) - 0.5), 0.0, 1.0)
                np.testing.assert_allclose(gain, np.log1p(0.2 * better), atol=1e-4)
                assert gain[0] > 0.02 and gain.min() > -1e-6
            whispered = np.where(labels > 0, 2, 0).astype(np.int8)  # nobody knows its bands
            assert evaluator.m_evaluate(features, whispered, bands) == pytest.approx(
                evaluator.m_evaluate(features, whispered, np.full((2, 10), np.nan))
            )
        except Exception:
            raise
        finally:
            pass

    def test_always_open_loses_against_telling_apart(self, tmp_path: Path) -> None:
        """Noise costs by the time it is let through; being always open earns no reward."""
        try:
            from tools.vad_training.formant_gradient_trainer.utils import Formant_Losses

            labels = np.zeros((8, 100), dtype=np.int8)
            labels[:2, 40:80], labels[2:4, 40:80] = 1, 2
            bands = np.zeros((8, 10), dtype=np.float32)
            bands[2:4] = np.nan  # whispered
            truth, wanted = torch.from_numpy(labels), torch.from_numpy(bands)

            def Loss(noise_open: float, whisper: float, hard: bool, **values: float) -> float:
                """Error of a network open for a share of all noise, with one whisper answer."""
                answers = np.full((1, 8, 100, N.OUTPUT_COUNT), 0.0, dtype=np.float32)
                answers[..., 0] = np.where(labels > 0, 0.2, -0.2)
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
            fair = {"survive_whisper": 1.0, "free_whisper": 1.0, "speech_power": 1.0}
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

    def test_every_kind_counts_the_same(self, tmp_path: Path) -> None:
        """The error does not change with the number of whispers; the kind costs when wrong."""
        try:
            from tools.vad_training.formant_gradient_trainer.utils import Formant_Losses

            labels = np.zeros((6, 100), dtype=np.int8)
            labels[:, 40:80] = np.array([1, 1, 1, 1, 2, 3])[:, None]
            nothing = torch.full((6, 10), float("nan"))
            answers = np.zeros((1, 6, 100, N.OUTPUT_COUNT), dtype=np.float32)
            answers[..., 0] = np.where(labels > 0, 0.5, -0.5)
            for kind in range(1, N.BAND_FIRST):
                answers[..., kind] = np.where(labels == kind, 0.5, -0.5)

            def Loss(values: np.ndarray, kinds: np.ndarray) -> float:
                """The error of one network."""
                return float(Formant_Losses(
                    torch, TrainingRating(), torch.from_numpy(values), torch.from_numpy(kinds),
                    nothing[: kinds.shape[0]], True,
                )[0])

            right = Loss(answers, labels)
            assert Loss(answers[:, [0, 4, 5]], labels[[0, 4, 5]]) == pytest.approx(right, abs=1e-5)
            swapped = answers[..., [0, 2, 1, *range(3, N.OUTPUT_COUNT)]]
            assert Loss(swapped, labels) > right + 0.25
            judge = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu")
            genomes = self.c_Genomes(tmp_path, 5)
            assert judge.m_compile(genomes)
            sound = np.random.default_rng(6).normal(size=(6, 100, 16)).astype(np.float32)
            same = Formant_Losses(
                torch, TrainingRating(), torch.from_numpy(judge.m_outputs(sound)),
                torch.from_numpy(labels), nothing, True,
            ).numpy()
            cuts = [TrainingRating().m_size_cut(**Population_Size(one)) for one in genomes]
            assert judge.m_evaluate(sound, labels, nothing.numpy()) == pytest.approx(
                same + np.array(cuts), abs=1e-4
            )
        except Exception:
            raise
        finally:
            pass

    def test_large_networks_run_apart_from_the_others(self, tmp_path: Path) -> None:
        """One far larger network gets its own run; no error changes by that."""
        try:
            genomes = self.c_Genomes(tmp_path, 6)
            for key in range(100, 160):  # neurons without links change nothing
                genomes[4].nodes[key] = copy.deepcopy(genomes[4].nodes[0])
                genomes[4].nodes[key].key = key
            assert Population_Outliers(genomes).tolist() == [False] * 4 + [True, False]
            assert not Population_Outliers(genomes[:4]).any()
            judge = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu")
            sound = np.random.default_rng(7).normal(size=(2, 2, 60, 16)).astype(np.float32)
            labels = np.zeros((2, 60), dtype=np.int8)
            labels[0, 30:] = 1
            batches = [(part, labels, np.full((2, 10), np.nan)) for part in sound]
            groups = Formant_Deal(np.random.default_rng(1), genomes, [genomes[5].key], 2)
            assert groups[0][0] == 5 and sorted(np.concatenate(groups)) == list(range(6))
            link = EvolutionRunFolder(tmp_path / "run")
            errors = Formant_Errors(judge, genomes, groups, batches, link)
            told = link.m_read_status()
            assert told["tested"] == 1 and told["batch_seconds"] >= 0.0, "for the window"
            leader = GenerationLeader.s_Read(link)
            assert leader is not None and leader["tested"] == leader["total"] == 6
            leads = [errors[group] - np.median(errors[group]) for group in groups]
            first = groups[int(np.argmin([lead.min() for lead in leads]))]
            assert leader["network"].key == genomes[first[np.argmin(errors[first])]].key
            assert GenerationLeader.s_Read(link, 1) is None, "from an older generation"
            for group, batch in zip(groups, batches, strict=True):
                assert judge.m_compile([genomes[index] for index in group])
                assert errors[group] == pytest.approx(judge.m_evaluate(*batch), abs=1e-5)
        except Exception:
            raise
        finally:
            pass
