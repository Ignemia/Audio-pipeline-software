"""FP1-T-18: formants 4 and 5 start switched off and only the switch-on mutation links them."""

import random
from pathlib import Path
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_neat_trainer.utils import Formant_Write_Settings
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.training_rating import TrainingRating

neat = pytest.importorskip("neat")


class TestFormantGenome:
    """A new network drives three formants; the other two have to be switched on."""

    @staticmethod
    def c_Population(folder: Path, count: int) -> tuple:
        """Return a fresh population of FormantGenome and its configuration."""
        try:
            from tools.vad_training.formant_genome import FormantGenome
            from tools.vad_training.guided_reproduction import GuidedReproduction

            random.seed(5)
            config = neat.Config(
                FormantGenome,
                GuidedReproduction,
                neat.DefaultSpeciesSet,
                neat.DefaultStagnation,
                str(Formant_Write_Settings(folder / "neat.cfg", count)),
            )
            population = neat.Population(config)
            return list(population.population.values()), config.genome_config
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_HighLinks(genome: Any) -> int:
        """Count links into the outputs of formants 4 and 5 or from the four high bands."""
        try:
            return sum(
                1 for source, target in genome.connections
                if target in (10, 11, 12, 13) or source in (-13, -14, -15, -16)
            )
        except Exception:
            raise
        finally:
            pass

    def test_high_formants_start_off_and_switch_on(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No high links at the start; about one child in ten switches one formant on."""
        try:
            genomes, settings = self.c_Population(tmp_path, 1500)
            assert all(self.c_HighLinks(genome) == 0 for genome in genomes)
            assert all(genome.m_get_active_formants() == (0, 1, 2) for genome in genomes)
            sizes = [Population_Size(genome) for genome in genomes]
            assert {size["neurons"] for size in sizes} == set(range(8, 13))
            assert max(TrainingRating().m_size_cut(**size) for size in sizes) <= 0.06, "accepted"
            hidden = {key for genome in genomes for key in genome.nodes if key >= N.OUTPUT_COUNT}
            assert len(hidden) == 12
            for genome in genomes:
                genome.mutate(settings)
            switched = [genome for genome in genomes if len(genome.m_get_active_formants()) > 3]
            assert all(len(genome.m_get_active_formants()) == 4 for genome in switched)
            assert abs(len(switched) / len(genomes) - K.HIGH_FORMANT_ON_PROBABILITY) < 0.025
            monkeypatch.setattr(K, "HIGH_FORMANT_ON_PROBABILITY", 0.0)
            quiet, settings = self.c_Population(tmp_path, 100)
            for genome in quiet:
                for _ in range(40):
                    genome.mutate(settings)
                assert self.c_HighLinks(genome) == 0
        except Exception:
            raise
        finally:
            pass

    def test_the_last_links_and_neurons_stay(self, tmp_path: Path) -> None:
        """An empty network has no link to copy: breeding it ended the whole training."""
        try:
            genomes, settings = self.c_Population(tmp_path, 60)
            genome = genomes[0]
            hidden = [key for key in genome.nodes if key >= N.OUTPUT_COUNT]
            for ends in [ends for ends in genome.connections if hidden[0] not in ends]:
                del genome.connections[ends]
            for _ in range(200):  # one neuron has all links: only the others may go
                genome.mutate_delete_node(settings)
            assert [key for key in genome.nodes if key >= N.OUTPUT_COUNT] == [hidden[0]]
            assert genome.connections
            for _ in range(200):
                genome.mutate_delete_connection()
            assert len(genome.connections) == 1
            assert genome.mutate_delete_node(settings) == -1
            next(iter(genome.connections.values())).enabled = False
            assert not genome.m_change_gates(1.0)  # all links off: no gate to reach
        except Exception:
            raise
        finally:
            pass
