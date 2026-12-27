"""Settings survive closing the window; a new rule reaches runs that already started."""

from pathlib import Path

import pytest

from tests.test_tools.test_run_drawing import TestRunDrawing as Runs
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.window_memory import WindowMemory

pytest.importorskip("neat")
pytest.importorskip("torch")


class TestWindowMemory:
    """Everything is on disk the moment it changes."""

    def test_values_and_damage(self, tmp_path: Path) -> None:
        """A second reader sees each change; a damaged file starts empty."""
        try:
            memory = WindowMemory(tmp_path)
            assert memory.m_set("runners_neat", 3) and memory.m_set("x", 1)
            assert memory.m_set("x", None)
            again = WindowMemory(tmp_path)
            assert again.m_get("runners_neat") == 3 and again.m_get("x", 7) == 7
            (tmp_path / WindowMemory.FILE).write_text("{broken")
            assert WindowMemory(tmp_path).m_get("runners_neat") is None
        except Exception:
            raise
        finally:
            pass

    def test_new_rule_reaches_a_started_run(self, tmp_path: Path) -> None:
        """The front runner stays and is judged by the new rule."""
        try:
            folder = Runs.c_Run(tmp_path) / "neat_seed0"
            link, rule = EvolutionRunFolder(folder), TrainingRating()
            before = link.m_read_status()["facts"]
            rule.m_from_dict({"speech_power": 1.0})
            settings = TrainingSettings("neat")
            settings.m_change({"generations": 5, "population": 60})
            settings.m_save(folder)
            link.m_send_command(link.RATING, rule.m_to_dict())
            store = FormantFeatureStore(tmp_path / "features", workers=1)
            trainer = FormantNeatTrainer(store, folder, checkpoint=link.m_find_checkpoint())
            assert trainer.m_evolve(0).m_is_ok()
            assert TrainingRating.s_Load(folder).m_speech_power == 1.0
            after = link.m_read_status()["facts"]
            assert rule.m_rate(after) >= rule.m_rate(before) - 1e-3
        except Exception:
            raise
        finally:
            pass
