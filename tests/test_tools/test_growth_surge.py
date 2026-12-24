"""Large networks while the rating stands still (growth surge)."""

import random
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Breeding
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.growth_surge import GrowthSurge

VALUES: dict[str, float] = {
    "grow_after": 2, "grow_neurons": 16, "grow_waves": 3, "grow_share": 24, "grow_parents": 2,
    "grow_children": 3, "grow_strength": 0.01, "new_at_once": 15, "new_links": 48,
}


class TestGrowthSurge:
    """Waves start after the set generations, grow, start over and end with a better rating."""

    def test_waves(self) -> None:
        """Two generations without a better rating bring the first wave."""
        try:
            surge = GrowthSurge(random.Random(1))
            ratings = [0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.6, 0.6]
            waves = [surge.m_tell(rating, VALUES.__getitem__) for rating in ratings]
            assert waves == [0, 0, 1, 2, 3, 1, 0, 0]
            never = {**VALUES, "grow_after": 0}
            assert [surge.m_tell(0.1, never.__getitem__) for _ in range(9)] == [0] * 9
        except Exception:
            raise
        finally:
            pass

    def test_neat_grows_until_the_rating_rises(self, tmp_path: Path) -> None:
        """A standing rating brings ever larger networks into neat's population."""
        try:
            population = Breeding.c_Population(tmp_path)
            population.config.reproduction_config.growth = VALUES
            population.config.genome_config.new_neurons = 15
            sizes = []

            def Score(genomes: list[tuple[int, Any]], _: Any) -> None:
                """Smaller is better, so only forced breeding keeps large ones; rating stands."""
                for _, genome in genomes:
                    genome.fitness = -float(len(genome.nodes))
                sizes.append(max(len(genome.nodes) for _, genome in genomes))
                population.reproduction.m_tell(0.5)

            population.run(Score, 7)
            assert len(population.population) == 60
            assert sizes[3] >= sizes[0] + 16, "the first wave"
            assert sizes[5] >= sizes[3] + 16, "the third wave is larger"
            assert max(sizes) <= K.MAX_NEURONS
            hidden = [len(g.nodes) - N.OUTPUT_COUNT for g in population.population.values()]
            assert sum(count > 24 for count in hidden) >= 4, "children half way to the large ones"
        except Exception:
            raise
        finally:
            pass
