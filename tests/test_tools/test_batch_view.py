"""The batches of a generation: what is kept of them, and the list next to the network."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from tests.test_tools.test_formant_neat_trainer import TestFormantNeatTrainer as Neat
from tests.test_tools.test_specialist_joiner import TestSpecialistJoiner as Joined
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.batch_log import BatchLog
from tools.vad_training.batch_view.utils import Batch_Generations, Batch_Lines, Batch_Past
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.training_settings import TrainingSettings


class TestBatchView:
    """Three batches; generation 2 is being tested."""

    RECORDS: list[dict[str, Any]] = [
        {"generation": 0.0, "batch": 1, "batches": [0.1, 0.1, 0.1]},  # other sounds
        {"generation": 1.0, "batch": 2, "batches": [0.8, 0.7, 0.6]},
        {"generation": 2.0, "batch": 2, "batches": [0.5, 0.75, 0.6],
         "batch_sizes": [[7, 397], [8, 120], [9, 90]]},
    ]

    def test_lines(self) -> None:
        """What a batch does now, its best so far, and all its generations on the same sounds."""
        try:
            pages = [{"error": 0.55, "neurons": 5, "links": 60}]
            past = [Batch_Past(self.RECORDS, pages, 3, batch) for batch in range(3)]
            assert [one["at"] for one in past[0]] == [1, 2, 3], "not those on other sounds"
            assert [one["at"] for one in past[1]] == [1, 2]
            lines = Batch_Lines(past, 3, 1, True)
            assert lines[0] == ("0", ("1", "0.550", "0.500", "2", "7 / 397"), "")
            assert lines[1][1] == ("2", "testing", "0.700", "1", ""), "that size was not kept"
            assert lines[2][1][1] == "waits" and lines[2][2] == "quiet"
            told = Batch_Generations(past[0])
            assert [line[0] for line in told] == ["3", "2", "1"]
            assert [line[1][3] for line in told] == ["", "new best", "new best"]
            done = Batch_Lines([part[:2] for part in past], 2, 3, False)
            assert [line[1][1] for line in done] == ["0.500", "0.750", "0.600"]
        except Exception:
            raise
        finally:
            pass

    def test_a_training_keeps_them(self, tmp_path: Path) -> None:
        """The best network of every batch is on disk, with the error that the history tells."""
        try:
            store, run = Neat.c_Cache(tmp_path), tmp_path / "run"
            run.mkdir()
            plan = TrainingSettings("neat")
            plan.m_change({"batches": 3, "population": 60, "generations": 2})
            plan.m_save(run)
            trainer = FormantNeatTrainer(store, run, population=60, generations=2)
            result = trainer.m_evolve(seed=0)
            assert result.m_is_ok(), result.m_get_message()
            for record in trainer.m_get_history():
                pages = BatchLog.s_Read(run, int(record["generation"]))
                assert len(pages) == len(record["batches"]) == len(record["batch_sizes"])
                told = [page["error"] for page in pages]
                assert told == pytest.approx(record["batches"], abs=2e-4)
                assert sum(page["tested"] for page in pages) == 60
                assert all(page["network"].nodes for page in pages)
            assert BatchLog.s_Read(run, 99) == [] == BatchLog.s_Sizes(run, 99)
        except Exception:
            raise
        finally:
            pass

    def test_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A click on a batch draws its best network, one below that of a generation."""
        try:
            runs = Studio.c_Runs(tmp_path)
            folder = runs / "specialists/round1/speech/stage1-1"
            genome = Joined.c_Parts(tmp_path)[VoiceKind.SPEECH]
            link = EvolutionRunFolder(folder)
            for generation, errors in enumerate(([0.6, 0.4], [0.5, 0.45])):
                log = BatchLog(folder, generation)
                for error in errors:
                    assert log.m_add([genome, genome], np.array([error, 0.9]))
            link.s_Write(folder / "history.jsonl", b"".join(
                b'{"generation": %d, "best_dev_loss": 0.5, "dev_loss": 0.5, "nodes": 30, '
                b'"links": 90, "batch": 1, "batches": %s}\n' % (number, errors)
                for number, errors in enumerate((b"[0.6, 0.4]", b"[0.5, 0.45]"))))

            def Visit(app: Any, page: Any) -> None:
                """Turn to the batches and pick."""
                lists, title = Studio.c_Part(page, "lists"), Studio.c_Part(page, "drawing").m_title
                assert page.m_open("speech", str(folder))
                view = lists.m_batches
                assert not view.m_frame.winfo_manager() and lists.m_turn(lists.BATCHES)
                assert view.m_frame.winfo_manager() and not lists.m_facts.winfo_manager()
                assert not view.m_generations.m_frame.winfo_manager(), "after the first click"
                rows = view.m_batches.m_table
                assert len(rows.get_children()) == 2 and "complete" in view.m_words.cget("text")
                rows.selection_set("1")
                app.m_window.update()
                assert title.cget("text").endswith("batch 2, generation 0"), title.cget("text")
                facts = Studio.c_Part(page, "lists").m_facts.cget("text")
                assert "Error 0.400" in facts and "Best of 2 networks" in facts
                assert len(view.m_generations.m_table.get_children()) == 2
                view.m_generations.m_table.selection_set("1")
                app.m_window.update()
                assert title.cget("text").endswith("batch 2, generation 1")
                assert page.m_refresh() and title.cget("text").endswith("batch 2, generation 1")
                assert page.m_whose(page.RUNNER) and "batch" not in title.cget("text")
                assert view.m_generations.m_table.selection() == ()
                assert lists.m_turn(lists.NETWORK) and lists.m_facts.winfo_manager()

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.MODELS)
        except Exception:
            raise
        finally:
            pass
