"""All generations of a run as one table, also for runs from before the log existed."""

import json
from pathlib import Path

import numpy as np
import pytest

from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.population_history import PopulationHistory
from tools.vad_training.population_importer import PopulationImporter
from tools.vad_training.population_log import PopulationLog

pytest.importorskip("neat")


class TestPopulationHistory:
    """One short NEAT run, read with its log and again without it."""

    def test_table_families_and_older_runs(self, tmp_path: Path) -> None:
        """Rows stay in place while a run grows; families lead back to the first generation."""
        try:
            run = tmp_path / "run"
            store = Problem.c_Cache(tmp_path)
            assert FormantNeatTrainer(store, run, 60, 4).m_evolve(0).m_is_ok()
            log, link, history = PopulationLog(run), EvolutionRunFolder(run), PopulationHistory(run)
            assert history.m_best() == -1 and history.m_update() and not history.m_update()
            rows = history.m_rows
            assert rows["key"].size == 60 * len(log.m_list())
            best = history.m_best()
            assert rows["generation"][best] == max(log.m_list()) and rows["place"][best] == 1
            assert not history.m_mine().any()
            above, below = history.m_family(best)
            assert not below, "nobody descends from the last generation"
            for older, younger in above:
                assert rows["generation"][older] == rows["generation"][younger] - 1
                assert rows["key"][older] in (rows["first"][younger], rows["second"][younger])
            if above:
                first = min(above, key=lambda line: rows["generation"][line[0]])[0]
                assert rows["generation"][first] == 0
                assert any(younger == best or rows["key"][younger] == rows["key"][best]
                           for _, younger in above)
                down = history.m_family(first)[1]
                assert set(down) & set(above), "the way down is the way up"
            network = history.m_network(best)
            assert network is not None and network.key == rows["key"][best]
            assert "place 1 of 60" in history.m_describe(best, (above, below))
            assert history.m_describe(10**9, ([], [])) == "" and history.m_network(10**9) is None

            text = (run / "history.jsonl").read_text(encoding="utf-8")
            records = [json.loads(line) for line in text.splitlines()]
            importer = PopulationImporter(run)
            assert importer.m_import(records) == 0 and not importer.s_IsImported(run)
            (run / PopulationLog.FOLDER).rename(tmp_path / "log")  # as in an older run
            assert importer.m_import(records) >= 4 and importer.s_IsImported(run)
            assert importer.m_import(records) == 0, "only once"
            older = PopulationHistory(run)
            assert older.m_update() and set(older.m_rows["generation"]) >= {0, 1, 2, 3}
            for number in range(4):
                winner = link.m_read_genome(number)
                place = np.flatnonzero((older.m_rows["generation"] == number)
                                       & (older.m_rows["key"] == winner.key))
                assert place.size == 1
                assert older.m_network(int(place[0])).connections.keys() == (
                    winner.connections.keys()
                )
            assert older.m_family(older.m_best())[1] == []
        except Exception:
            raise
        finally:
            pass
