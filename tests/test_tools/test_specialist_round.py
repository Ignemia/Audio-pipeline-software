"""The specialists' own kind of training: planning, runner limit, stopping and joining."""

import json
import pickle
import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from tests.test_tools.test_specialist_joiner import TestSpecialistJoiner as Joined
from tools.vad_training import specialist_round as package
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.hybrid_trainer import HybridTrainer
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.specialist_feature_store import SpecialistFeatureStore
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat
from tools.vad_training.training_settings import TrainingSettings

pytest.importorskip("neat")
pytest.importorskip("torch")
module = __import__(package.SpecialistRound.__module__, fromlist=["SpecialistRound"])


class TestSpecialistRound:
    """No real process is started; what the processes do is tested on its own, on the processor."""

    @staticmethod
    def c_Round(folder: Path) -> tuple[SpecialistRound, EvolutionRunStore]:
        """An empty runs folder and its specialists."""
        try:
            store = EvolutionRunStore(folder / "runs")
            store.m_root.mkdir(parents=True)
            return SpecialistRound(store, folder), store
        except Exception:
            raise
        finally:
            pass


    @staticmethod
    def c_Leader(folder: Path, patch: pytest.MonkeyPatch) -> Path:
        """Let a made-up network be the best one of the normal rounds."""
        try:
            path = folder / "leader.pkl"
            path.write_bytes(pickle.dumps((0.1, Joined.c_Parts(folder)[VoiceKind.SPEECH])))
            found = {"name": "NEAT 1", "file": str(path), "rating": 0.8}
            patch.setattr(module.ChampionSeeder, "m_find", lambda *_: found)
            return path
        except Exception:
            raise
        finally:
            pass


    @staticmethod
    def c_Scenes(folder: Path) -> Path:
        """A few scenes in which the bands say what is heard."""
        try:
            dice, features = np.random.default_rng(4), folder / "features"
            features.mkdir()
            for split in ("train", "dev"):
                labels = np.repeat(dice.integers(0, 4, (16, 4), dtype=np.int8), 25, axis=1)
                sound = dice.normal(0.0, 0.3, (16, 100, K.BAND_COUNT)).astype(np.float32)
                for kind in VoiceKind:
                    sound[:, :, int(kind)] += labels == int(kind)
                np.savez(features / f"features_{split}.npz", features=sound, labels=labels,
                         bands=np.full((16, 5, 2), np.nan))
            return features
        except Exception:
            raise
        finally:
            pass


    def test_plan_and_new_round(self, tmp_path: Path) -> None:
        """Four runs with a rule of their own; an open round goes on, a complete one is kept."""
        try:
            special, store = self.c_Round(tmp_path)
            assert special.m_specialists() == [] and special.m_plan(5.0)
            rows = special.m_specialists()
            assert [row["name"] for row in rows] == ["Speech", "Whisper", "Singing", "Noise"]
            assert not (store.m_root / "phases.json").exists(), "the normal plan is left alone"
            assert TrainingRating.s_Load(special.m_root).m_kinds_power == 0.0
            assert not special.m_plan(5.0), "an open round goes on"
            small = Path(special.m_result(SpecialistRound.SMALL)["folder"])
            EvolutionRunFolder(small).m_write_status(state="finished")
            assert special.m_plan(5.0)
            assert "round2" in special.m_specialists()[0]["folder"] and small.is_dir()
        except Exception:
            raise
        finally:
            pass


    def test_start_is_refused_while_rounds_train(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Never both kinds at once, never twice, and not without a network to start from."""
        try:
            started: list[Any] = []
            monkeypatch.setattr(module, "Queue_Spawn", lambda *part: started.append(part))
            special, store = self.c_Round(tmp_path)
            assert "Train NEAT" in special.m_start(2, 5.0)
            self.c_Leader(tmp_path, monkeypatch)
            Queue_Beat(store.m_root / TrainingRunQueue.STATE_FILE)
            assert special.m_start(2, 5.0) == SpecialistRound.BUSY and not started
            (store.m_root / TrainingRunQueue.STATE_FILE).unlink()
            assert special.m_start(2, 5.0) == "" and len(started) == 1
            command = started[0][0]
            assert command[command.index("--runners") + 1] == "2"
            assert special.m_is_active() and "already" in special.m_start(2, 5.0)
            assert not TrainingRunQueue(store, tmp_path).m_start_queue({"neat": 1})
            assert len(started) == 1
        except Exception:
            raise
        finally:
            pass


    def test_runner_limit_order_and_retry(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """At most as many as set; a crash gets one more try; joining comes last and alone."""
        try:
            special, _ = self.c_Round(tmp_path)
            self.c_Leader(tmp_path, monkeypatch)
            special.m_plan(5.0)
            most, begun, crashed = [0], [], [False]

            def Spawn(command: list[str], *_: Any) -> Any:
                """A process that ends after two looks; singing crashes the first time."""
                name = command[command.index("--target") + 1] if "--target" in command else "small"
                begun.append(name)
                fails = name == "singing" and not crashed[0]
                crashed[0] = crashed[0] or fails
                looks, folder = [0], next(
                    Path(f) for f in (*[r["folder"] for r in special.m_specialists()],
                                      special.m_result("small")["folder"]) if Path(f).name == name
                )
                EvolutionRunFolder(folder).m_write_status(state="running")

                def Poll() -> int | None:
                    """End after a while."""
                    looks[0] += 1
                    if looks[0] < 3:
                        return None
                    if looks[0] == 3 and not fails:
                        EvolutionRunFolder(folder).m_write_status(state="finished")
                    return 0
                return SimpleNamespace(poll=Poll)

            def Room(_: Any, __: Any, active: dict[str, Any], *___: Any) -> bool:
                """Always room; notes how many are at work."""
                most[0] = max(most[0], len(active) + 1)
                return True

            monkeypatch.setattr(module, "Queue_Spawn", Spawn)
            monkeypatch.setattr(module, "Queue_Has_Room", Room)
            monkeypatch.setattr(module, "Queue_Keep_Awake", bool)
            monkeypatch.setattr(module.TrainingRunQueue, "CHECK_SECONDS", 0.0)
            assert special.m_run(2) == 0
            assert most[0] == 2 and begun[-1] == "small" and begun.count("small") == 1
            assert sorted(begun[:-1]) == ["noise", "singing", "singing", "speech", "whisper"]
            assert not special.m_is_active()
            folder = Path(special.m_specialists()[0]["folder"])
            assert TrainingRating.s_Load(folder).m_kinds_power == 0.0
            assert TrainingSettings.s_Load(folder, "hybrid").m_get("minutes") == 5.0
            founder = EvolutionRunFolder(folder).m_read_file(SpecialistRound.FOUNDER)
            assert LayerDepthBuilder.s_Driven(founder) == [0]
        except Exception:
            raise
        finally:
            pass


    def test_trains_joins_and_shrinks(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The real work of the processes in a few seconds: a specialist, joining, shrinking."""
        try:
            special, store = self.c_Round(tmp_path)
            features = self.c_Scenes(tmp_path)
            leader = self.c_Leader(tmp_path, monkeypatch)
            monkeypatch.setattr("torch.cuda.is_available", lambda: False)
            quick = TrainingSettings("hybrid")
            quick.m_change({"train_seconds": 0.2, "scenes": 8, "excerpt": 1, "population": 6,
                            "group": 6, "elites": 1})
            quick.m_save(store.m_root)
            special.m_plan(0.1)
            assert special.m_minutes() == 0.1
            assert special.m_join().m_is_err(), "nothing is trained yet"
            speech = Path(special.m_specialists()[0]["folder"])
            hidden: Any = special
            hidden._SpecialistRound__m_prepare(speech, {"minutes": 0.1})
            trainer = HybridTrainer(SpecialistFeatureStore(features, VoiceKind.SPEECH), speech)
            done = trainer.m_evolve(0, str(speech / SpecialistRound.FOUNDER))
            assert done.m_is_ok(), done.m_get_message()
            made = EvolutionRunFolder(speech).m_read_genome()
            assert LayerDepthBuilder.s_Driven(made) == [0], "still one answer after breeding"
            for row in special.m_specialists()[1:]:
                folder = Path(row["folder"])
                folder.mkdir(parents=True)
                shutil.copy(leader, folder / EvolutionRunFolder.FRONT_RUNNER)
            joined = special.m_join()
            assert joined.m_is_ok() and Path(str(joined.m_get_data())).is_file(), (
                joined.m_get_message()
            )
            rows = special.m_specialists()
            assert all(0.0 <= row["exam"]["right"] <= 1.0 for row in rows)
            whole, small = (special.m_result(name) for name in ("joined", "small"))
            assert whole["state"] == small["state"] == "finished"
            assert small["size"]["links"] <= whole["size"]["links"]
            assert whole["rating"] is not None and small["rating"] is not None
            assert json.loads((speech / "exam.json").read_text("utf-8"))["refused"]
        except Exception:
            raise
        finally:
            pass
