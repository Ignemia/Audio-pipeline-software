"""TrainingSettings, batches of candidates, and copies placed into each batch."""

from pathlib import Path

import pytest

from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.training_settings import TrainingSettings


class TestTrainingSettings:
    """What the settings panel writes is what the trainers do."""

    def test_values_limits_and_files(self, tmp_path: Path) -> None:
        """Methods share one file; impossible values name the setting and change nothing."""
        try:
            neat, gru = TrainingSettings("neat"), TrainingSettings("gru")
            assert neat.m_change({"population": "500", "keep": 8, "unknown": 1})
            gru.m_change({"units": 12})
            assert neat.m_save(tmp_path) and gru.m_save(tmp_path)
            assert TrainingSettings.s_Load(tmp_path, "neat").m_to_dict() == neat.m_to_dict()
            assert TrainingSettings.s_Load(tmp_path, "gru").m_get("units") == 12
            for wrong in ({"batches": 0}, {"batches": 1.5}, {"population": "many"}):
                with pytest.raises(ValueError):
                    neat.m_change({"keep": 99, **wrong})
            assert neat.m_get("keep") == 8
        except Exception:
            raise
        finally:
            pass

    def test_batches_generations_and_copies(self, tmp_path: Path) -> None:
        """Three batches change scenes every two generations; live changes and copies arrive."""
        try:
            pytest.importorskip("neat")
            pytest.importorskip("torch")
            from tools.vad_training.formant_neat_trainer import FormantNeatTrainer

            store, run = Problem.c_Cache(tmp_path), tmp_path / "run"
            settings = TrainingSettings("neat")
            settings.m_change({"generations": 5, "population": 90, "batches": 3, "keep": 2,
                               "scenes": 8})
            settings.m_save(run)
            trainer = FormantNeatTrainer(store, run)
            assert trainer.m_evolve(0).m_is_ok()
            history, link = trainer.m_get_history(), EvolutionRunFolder(run)
            assert [record["batch"] for record in history] == [1, 1, 2, 2, 3]
            assert all(len(record["batches"]) == 3 for record in history)
            assert link.m_read_status()["generation"] == 5
            design = link.m_read_genome()
            link.m_send_command(link.CHILD, ManualChildRequest(design, 1, copies=2, per_batch=True))
            link.m_send_command(
                link.SETTINGS, {"generations": 7, "population": 120, "batches": 2}
            )
            again = FormantNeatTrainer(store, run, checkpoint=link.m_find_checkpoint())
            assert again.m_evolve(0).m_is_ok()
            status = link.m_read_status()
            assert (status["generation"], status["population"], status["batches"]) == (7, 120, 2)
            assert len(again.m_get_history()[-1]["batches"]) == 2 and status["kind"] == "guided"
        except Exception:
            raise
        finally:
            pass
