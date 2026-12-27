"""The best rated network stays the front runner and stays in the population."""

import pickle
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from tests.test_tools.test_hybrid_trainer import TestHybridTrainer as Networks
from tools.vad_training.hybrid_breeder import HybridBreeder
from tools.vad_training.open_start import OpenStart
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class TestChampionKept:
    """A generation that is worse never pushes the champion out."""

    def test_an_exact_copy_is_in_every_next_population(self, tmp_path: Path) -> None:
        """Even when every other network has a higher fitness than it."""
        try:
            plan = TrainingSettings("hybrid")
            plan.m_change({"population": 12, "elites": 2})
            breeder = HybridBreeder(plan, 1)
            start = RoundParents()
            start.m_best = Networks.c_Genome(tmp_path)
            family = breeder.m_founders(start)
            champion = pickle.loads(pickle.dumps(family[-1]))
            values = [link.weight for link in champion.connections.values()]
            for _ in range(3):
                for number, genome in enumerate(family):
                    lost = genome.key == champion.key
                    genome.fitness = -100.0 if lost else float(number)
                family = breeder.m_next(family, champion=champion)
                assert len(family) == 12
                copies = [genome for genome in family if genome.key == champion.key]
                assert len(copies) == 1 and copies[0] is not champion
                assert np.allclose([x.weight for x in copies[0].connections.values()], values)
        except Exception:
            raise
        finally:
            pass

    def test_pushed_in_network_is_judged(self) -> None:
        """Also with one of the highest errors; a winner is not named twice."""
        try:
            members = [SimpleNamespace(key=key) for key in range(12)]
            judged = OpenStart.s_Judged(
                np.arange(12.0), members, [11, 0], TrainingRating(), float("inf"))
            assert judged == [0, 1, 2, 3, 4, 5, 6, 7, 11]
        except Exception:
            raise
        finally:
            pass
