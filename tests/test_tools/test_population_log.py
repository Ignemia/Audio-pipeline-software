"""Every network of a generation is kept with its result, its parents and its values."""

from pathlib import Path

import numpy as np
import pytest

from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.training_settings import TrainingSettings

neat = pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestPopulationLog:
    """Written by NEAT and HYBRID runs, read by the window."""

    def test_neat_run(self, tmp_path: Path) -> None:
        """Pages are complete, parents are in the page before, networks come back unchanged."""
        try:
            from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
            from tools.vad_training.formant_neat_trainer.utils import SCORED

            run = tmp_path / "run"
            assert FormantNeatTrainer(Problem.c_Cache(tmp_path), run, 60, 3).m_evolve(0).m_is_ok()
            log, link = PopulationLog(run), EvolutionRunFolder(run)
            assert log.m_list() == [0, 1, 2] and log.m_read(7) == {}
            pages = [log.m_read(number) for number in log.m_list()]
            assert all(page["key"].size == 60 for page in pages)
            assert (pages[0]["first"] == -1).all(), "the first networks have no parents"
            born = pages[1]["first"] >= 0
            assert born.sum() > 40 and set(pages[1]["first"][born]) <= set(pages[0]["key"])
            scored = np.isfinite(pages[1]["score"])
            assert scored.sum() == min(60, SCORED), "the best ones are scored"
            assert set(pages[2]["first"][pages[2]["first"] >= 0]) <= set(
                pages[1]["key"]
            ) | set(pages[0]["key"])
            winner, pattern = link.m_read_genome(1), link.m_read_genome()
            again = log.m_network(1, winner.key, pattern)
            assert set(again.connections) == set(winner.connections)
            assert again.connections.keys() == winner.connections.keys()
            for key, one in winner.connections.items():
                assert again.connections[key].weight == pytest.approx(one.weight, rel=1e-6)
                assert again.connections[key].enabled == one.enabled
            assert again.nodes.keys() == winner.nodes.keys()
            assert log.m_network(1, 10**9, pattern) is None
            bred = set(pages[2]["first"]) | set(pages[2]["second"])
            for page, number in ((pages[1], 1), (pages[2], 2)):
                known = {int(key) for key in page["key"]
                         if log.m_network(number, int(key), pattern) is not None}
                if number == 2:
                    assert len(known) == 60, "the last generation is whole"
                    continue
                best = set(page["key"][np.argsort(page["error"])[: log.BEST]].tolist())
                assert known == best | {int(key) for key in bred if key in page["key"]}
        except Exception:
            raise
        finally:
            pass

    def test_hybrid_run_with_a_like(self, tmp_path: Path) -> None:
        """A liked network stays under its number, its children are known, also after a pause."""
        try:
            from tools.vad_training.hybrid_trainer import HybridTrainer

            store, run = Problem.c_Cache(tmp_path), tmp_path / "run"
            genome, link = Problem.c_Genome(tmp_path), EvolutionRunFolder(run)
            plan = TrainingSettings("hybrid")
            plan.m_change({"generations": 2, "population": 10, "group": 10, "train_seconds": 0.2,
                           "minutes": 5, "final_share": 0, "scenes": 8, "layers_max": 3,
                           "elites": 1, "liked_share": 20, "liked_keep": 9})
            plan.m_save(run)
            assert HybridTrainer(store, run).m_evolve(0, genome).m_is_ok()
            log = PopulationLog(run)
            assert log.m_list() == [0, 1]
            page = log.m_read(1)
            assert page["key"].size == len(set(page["key"].tolist())) == 10
            assert set(page["first"][page["first"] >= 0]) <= set(log.m_read(0)["key"])
            assert np.isfinite(page["score"]).all() and not page["mark"].any()
            worst = int(page["key"][int(np.argmax(page["error"]))])
            liked = LikedNetwork(log.m_network(1, worst, link.m_read_genome()), "test", str(run))
            plan.m_change({"generations": 5})
            plan.m_save(run)
            link.m_send_command(link.LIKE, liked)
            assert HybridTrainer(store, run).m_evolve(0).m_is_ok()
            assert log.m_list() == [0, 1, 2, 3, 4]
            keepers = [set(log.m_read(n)["key"][log.m_read(n)["mark"] > 0].tolist())
                       for n in (3, 4)]
            kept = keepers[0] & keepers[1]
            assert kept and all(len(marked) >= 3 for marked in keepers), "itself and two children"
            assert link.m_read_status()["liked"]["networks"] == 1
        except Exception:
            raise
        finally:
            pass
