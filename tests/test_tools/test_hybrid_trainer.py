"""HYBRID: trained networks breed; numbers of neurons and layers change; the app agrees."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import EvolvedSpeechNetwork, SpeechNetworkWeights
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.generation_leader import GenerationLeader
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.training_settings import TrainingSettings

neat = pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestHybridTrainer:
    """The versions by depth, the breeding rules, the shared training and the whole run."""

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

            weights = Population_Genome_Weights(
                genome, np.zeros(16), np.ones(16), N.OUTPUT_COUNT
            )
            again = SpeechNetworkWeights.s_FromDict(weights.m_to_dict()).m_get_data()
            assert again is not None
            network, rows, out = EvolvedSpeechNetwork(again), [], np.zeros(N.OUTPUT_COUNT)
            for hop in sound:
                assert network.m_step_into(hop, out)
                rows.append(out.copy())
            return np.array(rows)
        except Exception:
            raise
        finally:
            pass

    def test_depths_and_training_match_the_app(self, tmp_path: Path) -> None:
        """Deeper versions behave nearly the same; trained side by side they equal the app."""
        try:
            from tools.vad_training.layer_depth_builder import LayerDepthBuilder

            genome = self.c_Genome(tmp_path)
            now, builder = LayerDepthBuilder.s_Depth(genome), LayerDepthBuilder(5, 0)
            versions = {depth: builder.m_build(genome, depth) for depth in range(1, 9)}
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
            after = network.m_forward(heard).detach()
            for index in range(8):
                app = self.c_App(network.m_genome(index), sound)
                assert np.allclose(app, after[index, 0].numpy(), atol=1e-4)
        except Exception:
            raise
        finally:
            pass

    def test_breeding(self, tmp_path: Path) -> None:
        """Neurons, links and layers come and go within the limits; values are inherited."""
        try:
            from tools.vad_training.hybrid_breeder import HybridBreeder
            from tools.vad_training.layer_depth_builder import LayerDepthBuilder
            from tools.vad_training.population_evaluator.utils import Population_Trained_Values

            plan = TrainingSettings("hybrid")
            plan.m_change({"population": 40, "layers_min": 2, "layers_max": 5, "elites": 3,
                           "layer_neurons": 3, "change_layers": 40})
            breeder = HybridBreeder(plan, 1)
            start = RoundParents()
            start.m_best = self.c_Genome(tmp_path)
            family = breeder.m_founders(start)
            first = {len(genome.nodes) for genome in family}
            plain = family[-1]  # a random one: its shape does not depend on earlier tests
            extra = len(plain.nodes) - N.OUTPUT_COUNT - 3
            assert K.NEAT_HIDDEN_LEAST <= extra <= K.NEAT_HIDDEN_MOST, "two layers"
            own, base, again = family[1:3], family[0], RoundParents()
            again.m_best, again.m_bests, again.m_finals = own[0], [own[0]], [own[1]]
            again.m_base = again.m_guest = base
            again.m_guests = [base]
            heirs = HybridBreeder(plan, 2).m_founders(again)
            assert len(heirs) == 40
            probe = np.random.default_rng(2).normal(0.0, 1.0, (20, 16))
            for genome, heir in zip((own[0], base, own[1]), heirs, strict=False):
                assert np.allclose(self.c_App(genome, probe), self.c_App(heir, probe), atol=1e-6)
            numbers = [{k for k in heir.nodes if k >= N.OUTPUT_COUNT} for heir in heirs[:2]]
            assert not numbers[0] & numbers[1], "no neuron is mistaken for another"
            links = [len(genome.connections) for genome in (breeder.m_mutated(plain)
                                                            for _ in range(200))]
            smaller = np.mean([count < len(plain.connections) for count in links])
            assert 0.45 < smaller < 0.75 and min(links) < 0.65 * len(plain.connections)
            assert max(links) > len(plain.connections), "a few grow"
            sound = np.random.default_rng(1).normal(0.0, 1.0, (20, 16))
            for _ in range(6):
                for number, genome in enumerate(family):
                    genome.fitness = float(number)
                best = family[-1]
                family = breeder.m_next(family)
                assert len(family) == 40 and any(genome is best for genome in family[:3])
                known: dict[Any, int] = {}
                for genome in family:
                    assert 2 <= LayerDepthBuilder.s_Depth(genome) <= 5
                    assert len(genome.nodes) <= K.MAX_NEURONS
                    assert Population_Trained_Values(genome) <= K.MAX_TRAINED_VALUES
                    hidden = {key for key in genome.nodes if key >= N.OUTPUT_COUNT}
                    assert hidden == set(genome.layer_plan) and any(
                        ends[1] == 0 for ends in genome.connections
                    )
                    for ends, link in genome.connections.items():
                        assert known.setdefault(ends, link.innovation) == link.innovation
                    assert np.isfinite(self.c_App(genome, sound)).all()
                assert len(set(known.values())) == len(known)
            sizes = {len(genome.nodes) for genome in family}
            assert len(first) > 1 and len(sizes) > 3
            mother, father = family[0], breeder.s_Copy(family[0])
            for link in father.connections.values():
                link.weight = 7.0
            mother.fitness, father.fitness = 2.0, 1.0
            child = breeder.m_crossed(father, mother)
            share = np.mean([link.weight == 7.0 for link in child.connections.values()])
            assert set(child.connections) == set(mother.connections) and 0.05 < share < 0.95
            most = max(len(genome.nodes) for genome in family) - N.OUTPUT_COUNT
            assert most >= 32, "a standing rating brought large networks"
        except Exception:
            raise
        finally:
            pass

    def test_plan_survives_neat_and_editing(self, tmp_path: Path) -> None:
        """NEAT children and hand-made layers keep the number of layers."""
        try:
            from tools.vad_training.genome_editor import GenomeEditor
            from tools.vad_training.guided_reproduction import GuidedReproduction
            from tools.vad_training.layer_depth_builder import LayerDepthBuilder

            deep = LayerDepthBuilder(3, 0).m_build(self.c_Genome(tmp_path), 6)
            other, child = LayerDepthBuilder(3, 0).m_build(deep, 6), type(deep)(7)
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

    def test_run_learns_and_continues(self, tmp_path: Path) -> None:
        """Generations improve the network, also from a GRU; a stopped run goes on."""
        try:
            from tools.vad_training.champion_seeder import ChampionSeeder
            from tools.vad_training.enums import FormantModelKind
            from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
            from tools.vad_training.hybrid_trainer import HybridTrainer

            store, run, gru = Problem.c_Cache(tmp_path), tmp_path / "run", tmp_path / "gru"
            small = TrainingSettings("gru")
            small.m_change({"steps": 20, "check_every": 10, "units": 6, "layers": 1})
            small.m_save(gru)
            assert FormantGradientTrainer(store, gru).m_train(FormantModelKind.GRU, 0).m_is_ok()
            plan = TrainingSettings("hybrid")
            plan.m_change({"generations": 3, "population": 8, "group": 4, "train_seconds": 0.7,
                           "minutes": 0.6, "final_share": 10, "scenes": 8, "excerpt": 2,
                           "layer_neurons": 2, "layers_max": 3, "learning_rate": 0.02})
            plan.m_save(run)
            (gru / "best_model.pt").replace(run / ChampionSeeder.GRU)
            genome, link = Problem.c_Genome(tmp_path), EvolutionRunFolder(run)
            trainer = HybridTrainer(store, run)
            link.m_send_command(link.STOP)
            assert trainer.m_evolve(0, genome).m_get_message() == "stopped"
            assert link.m_read_status()["state"] == "stopped"
            result = HybridTrainer(store, run).m_evolve(0, genome)
            assert result.m_is_ok(), result.m_get_message()
            assert Path(str(result.m_get_data())).is_file()
            lines = (run / HybridTrainer.HISTORY).read_text("utf-8").splitlines()
            history = [__import__("json").loads(line) for line in lines]
            assert history[-1]["best_dev_loss"] < history[0]["dev_loss"]
            assert [line["generation"] for line in history[:3]] == [0, 1, 2]
            assert len(history) >= 4, "the final training is recorded too"
            assert history[-1]["facts"]["neurons"] > 0, "for the curve of the points"
            assert link.m_read_genome(1) is not None and link.m_read_genome() is not None
            assert link.m_read_status()["state"] == "finished"
            leader = GenerationLeader.s_Read(link)
            assert leader is not None and leader["tested"] == leader["total"] > 1
            assert leader["network"].nodes and leader["error"] < history[0]["dev_loss"] * 2
            plan.m_change({"generations": 5})
            plan.m_save(run)
            assert HybridTrainer(store, run).m_evolve(0).m_is_ok(), "goes on without a start"
            more = (run / HybridTrainer.HISTORY).read_text("utf-8").splitlines()
            assert len(more) > len(history)
        except Exception:
            raise
        finally:
            pass

    def test_shrinking_keeps_the_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The final training refuses a small network that got worse although its rating did not."""
        try:
            from tools.vad_training.hybrid_breeder.utils import NEARLY
            from tools.vad_training.hybrid_trainer import HybridTrainer
            from tools.vad_training.network_pruner import NetworkPruner
            from tools.vad_training.training_rating import TrainingRating

            monkeypatch.setattr(TrainingRating, "m_quality", lambda *_: 0.9)
            store, run = Problem.c_Cache(tmp_path), tmp_path / "run"
            real, before = NetworkPruner.m_start_from, []

            def Start(pruner: NetworkPruner, rating: float) -> bool:
                """Note how many generations the main training had."""
                before.append(len((run / HybridTrainer.HISTORY).read_text("utf-8").splitlines()))
                return real(pruner, rating)

            monkeypatch.setattr(NetworkPruner, "m_start_from", Start)
            plan = TrainingSettings("hybrid")
            assert plan.m_change({
                "population": 8, "group": 4, "train_seconds": 0.7, "minutes": 0.2, "scenes": 8,
                "final_share": 50, "excerpt": 2, "layer_neurons": 2, "layers_max": 3,
            })
            plan.m_save(run)
            assert HybridTrainer(store, run).m_evolve(0, Problem.c_Genome(tmp_path)).m_is_ok()
            lines = (run / HybridTrainer.HISTORY).read_text("utf-8").splitlines()
            history = [__import__("json").loads(line) for line in lines]
            links = [line["links"] for line in history]
            assert links[-1] < max(links), "the example must shrink"
            champion = history[before[0] - 1]["best_dev_loss"]
            assert history[-1]["best_dev_loss"] <= champion * (1.0 + NEARLY) + 1e-6
        except Exception:
            raise
        finally:
            pass

    def test_whispers_count_the_same_everywhere(self, tmp_path: Path) -> None:
        """Both scorers add the penalty; an ended run without the measurement gets it."""
        try:
            from tools.vad_training.formant_gradient_trainer.utils import Formant_Losses
            from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
            from tools.vad_training.population_evaluator import PopulationEvaluator
            from tools.vad_training.run_measurer import RunMeasurer
            from tools.vad_training.training_rating import TrainingRating

            rng, genome = np.random.default_rng(3), self.c_Genome(tmp_path)
            features = rng.normal(0.0, 1.0, (6, 80, 16)).astype(np.float32)
            labels = np.zeros((6, 80), dtype=np.int8)
            labels[:2, 30:70], labels[2:4, 30:70] = 1, 2
            bands = rng.uniform(-0.5, 0.5, (6, 10)).astype(np.float32)
            bands[2:] = np.nan  # scenes 2 and 3 are whispered, 4 and 5 quiet
            found = []
            for free in (1.0, 0.02):
                rating = TrainingRating()
                rating.m_from_dict({"free_whisper": free})
                judge = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu", rating)
                assert judge.m_compile([genome])
                loss = float(judge.m_evaluate(features, labels, bands)[0])
                answers = torch.from_numpy(judge.m_outputs(features))
                truth, wanted = torch.from_numpy(labels), torch.from_numpy(bands)
                same = Formant_Losses(torch, rating, answers, truth, wanted, True)
                size = EvolvedTorchNetwork(torch, [genome], 16, "cpu").m_get_sizes()[0]
                cut = rating.m_size_cut(**size)
                assert loss == pytest.approx(float(same[0]) + cut, abs=1e-4)
                found.append(loss)
            missed = float((answers[0, 2:4, 30:70, 0] <= 0.0).float().mean())
            assert missed > 0.0, "the example must drop something"
            assert found[1] - found[0] == pytest.approx(rating.m_whisper_cut(missed), abs=1e-4)

            run = tmp_path / "neat"
            store = Problem.c_Cache(tmp_path)
            assert FormantNeatTrainer(store, run, 60, 1).m_evolve(0).m_is_ok()
            link = EvolutionRunFolder(run)
            facts = link.m_read_status()["facts"]
            old = {key: value for key, value in facts.items() if key != "open_noise"}
            link.m_write_status(facts=old)
            row = {"facts": old, "folder": str(run), "state": "running"}
            measurer = RunMeasurer(tmp_path)
            assert measurer.m_update([row]) == 0, "a running run is left alone"
            assert measurer.m_update([{**row, "state": "finished"}]) == 1
            again = EvolutionRunFolder(run).m_read_status()["facts"]
            assert "whisper_apart" in again and len(again["kinds"]) == 3
            assert (again["neurons"], again["links"]) == (facts["neurons"], facts["links"])
            assert again["speech"] == pytest.approx(facts["speech"], abs=1e-3)
            (run / EvolutionRunFolder.FRONT_RUNNER).unlink()  # early runs kept only the app model
            plain = measurer.m_measure(run)
            assert plain["speech"] == pytest.approx(facts["speech"], abs=1e-3)
            assert plain["neurons"] == facts["neurons"]
        except Exception:
            raise
        finally:
            pass
