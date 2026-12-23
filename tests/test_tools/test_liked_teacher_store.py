"""A liked GRU teaches, whatever its score; a finished translation is not made again."""

import json
import os
import time
from pathlib import Path
from typing import Any

from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.liked_teacher_store import LikedTeacherStore
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class TestLikedTeacherStore:
    """Two GRU runs with made-up measurements."""

    @staticmethod
    def c_Run(folder: Path, heard: float) -> bool:
        """A finished GRU run whose file is only a text."""
        try:
            link = EvolutionRunFolder(folder)
            facts = {**TrainingRating.AVERAGE_VOICE, "opening_error": 0.1, "noise": 0.2,
                     "whisper": 0.0, "open_speech": heard, "open_whisper": heard,
                     "open_singing": heard, "open_noise": 0.2, "kinds": [heard] * 3}
            link.m_write_status(state="finished", kind="gru", facts=facts)
            record = {"step": 1, "dev_loss": 1.0, "best_dev_loss": 1.0, "dev_auc": 0.9}
            (folder / "history.jsonl").write_text(json.dumps(record) + "\n", encoding="utf-8")
            (folder / "best_model.pt").write_text(f"{folder.name} {heard}", encoding="utf-8")
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Row(store: EvolutionRunStore, name: str) -> dict[str, Any]:
        """The run as the window sees it."""
        try:
            return next(row for _, group in store.m_read_phases() for row in group
                        if row["name"] == name)
        except Exception:
            raise
        finally:
            pass

    def test_like_decides_the_teacher(self, tmp_path: Path) -> None:
        """It counts at once and in the next round, then no longer."""
        try:
            store = EvolutionRunStore(tmp_path)
            likes, seeder = LikedTeacherStore(store), ChampionSeeder(store)
            self.c_Run(tmp_path / "gru_seed0", 0.95)
            self.c_Run(tmp_path / "gru_seed1", 0.80)
            leader = seeder.m_find("gru")
            assert leader is not None and leader["name"] == "GRU 1"
            row = self.c_Row(store, "GRU 2")
            mark = likes.m_like(row)
            assert likes.m_marks("GRU 2") == [mark] == [likes.s_Mark(tmp_path / "gru_seed1")]
            liked = seeder.m_find("gru")
            assert liked is not None and liked["name"] == "GRU 2"
            stamp = likes.s_Stamp(tmp_path / "gru_seed1/best_model.pt")
            assert seeder.m_translation(liked).name == stamp, "the copy shares its translation"
            assert likes.m_forget("GRU 2", mark) == 1
            again = seeder.m_find("gru")
            assert again is not None and again["name"] == "GRU 1"
            likes.m_like(row)
            likes.m_like(self.c_Row(store, "GRU 1"))
            assert store.m_new_round() == 2
            started = []
            for number in range(3):
                folder = tmp_path / f"round2/gru_seed{number}"
                TrainingSettings("gru").m_save(folder)
                started.append(seeder.m_give(folder, "gru"))
                assert (folder / seeder.GRU).is_file()
            assert started == ["GRU 1", "GRU 2", "GRU 1"], "each run starts from one of them"
            self.c_Run(tmp_path / "round2/gru_seed0", 0.5)
            assert store.m_new_round() == 3 and likes.m_current() == []
        except Exception:
            raise
        finally:
            pass

    def test_translated_gru_stays_until_a_better_one_trains(self, tmp_path: Path) -> None:
        """A changed rule may put another old GRU first: that alone is no reason to translate."""
        try:
            store = EvolutionRunStore(tmp_path)
            seeder, now = ChampionSeeder(store), time.time()
            self.c_Run(tmp_path / "gru_seed0", 0.95)
            self.c_Run(tmp_path / "gru_seed1", 0.80)
            for number in (0, 1):
                os.utime(tmp_path / f"gru_seed{number}/history.jsonl", (now - 100, now - 100))
            place = seeder.m_translation({"file": str(tmp_path / "gru_seed1/best_model.pt")})
            TrainingSettings("hybrid").m_save(place)
            EvolutionRunFolder(place).m_write_status(state="finished", copied=0.02)
            (place / EvolutionRunFolder.FRONT_RUNNER).write_bytes(b"x")
            leader = seeder.m_find("gru")
            assert leader is not None and leader["name"] == "GRU 2"
            assert seeder.m_needs_translation() is None
            self.c_Run(tmp_path / "gru_seed2", 0.70)
            os.utime(tmp_path / "gru_seed2/history.jsonl", (now + 100, now + 100))
            worse = seeder.m_needs_translation()
            assert worse is None, "a new GRU has to be better, too"
            self.c_Run(tmp_path / "gru_seed3", 0.97)
            os.utime(tmp_path / "gru_seed3/history.jsonl", (now + 100, now + 100))
            better = seeder.m_needs_translation()
            assert better is not None and better["name"] == "GRU 4"
        except Exception:
            raise
        finally:
            pass
