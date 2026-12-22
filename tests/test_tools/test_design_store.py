"""DesignStore: designs survive, wait for their runner and reach it once."""

import pickle
from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Problem
from tools.vad_training.design_store import DesignStore
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.manual_child_request import ManualChildRequest

pytest.importorskip("neat")


class TestDesignStore:
    """Saved, old-style and draft designs; sending now and later."""

    def test_designs_are_kept_and_delivered(self, tmp_path: Path) -> None:
        """A live run gets a design at once, any other runner when it starts next."""
        try:
            genome: Any = Problem.c_Population(tmp_path).population[1]
            store, run = DesignStore(tmp_path), tmp_path / "round5" / "neat_seed1"
            assert store.m_list() == [] and store.m_read_draft() is None
            assert store.m_save_draft(genome, genome, "NEAT 2", str(run))
            assert store.m_list() == [], "a draft is not a saved design"
            assert store.m_save(genome, genome, "NEAT 2", str(run))
            (run / "designs").mkdir(parents=True)
            (run / "designs" / "0001.pkl").write_bytes(pickle.dumps(genome))
            opened = [store.m_open(path) for _, path in store.m_list()]
            assert len(opened) == 2
            assert all(d and len(d["genome"].nodes) == len(genome.nodes) for d in opened)
            assert {d["folder"] for d in opened if d} == {str(run)}

            request = ManualChildRequest(genome, 1, copies=3)
            live = {"name": "NEAT 1", "folder": str(tmp_path / "a"), "state": "running",
                    "status": {"population": 200, "batches": 2}}
            over = {**live, "name": "NEAT 2", "folder": str(run), "state": "finished"}
            assert store.m_measure(live) == (200, 2) and store.m_measure(over)[0] == 1024
            assert store.m_send(live, request) and not store.m_send(over, request)
            sent = EvolutionRunFolder(tmp_path / "a").m_take_commands()
            assert [name for name, _ in sent] == [EvolutionRunFolder.CHILD]
            assert store.m_count_waiting() == {"NEAT 2": 1}
            later = tmp_path / "round6" / "neat_seed1"
            assert store.m_deliver("NEAT 1", later) == 0
            assert store.m_deliver("NEAT 2", later) == 1
            (later / "history.jsonl").write_text("{}")
            assert store.m_deliver("NEAT 2", later) == 0, "the run has them already"
            assert EvolutionRunFolder(later).m_take_commands()[0][1].m_copies == 3
            store.m_send(over, request)
            assert store.m_withdraw() == 1 and store.m_count_waiting() == {}
            assert len(store.m_list()) == 2
        except Exception:
            raise
        finally:
            pass
