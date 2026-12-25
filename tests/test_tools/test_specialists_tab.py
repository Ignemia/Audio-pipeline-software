"""The page of the specialists in the real window: cards, words, its button and its refusals."""

import json
import pickle
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from tests.test_tools.test_automatic_view import TestAutomaticView as Window
from tests.test_tools.test_specialist_joiner import TestSpecialistJoiner as Joined
from tools.vad_training.evolution_monitor_app import EvolutionMonitorApp
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_gradient_trainer.utils import Formant_Store_Evolved
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.monitor_pages import MonitorPages
from tools.vad_training.specialist_joiner import SpecialistJoiner
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialists_tab import SpecialistsTab
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat

pytest.importorskip("customtkinter")
pytest.importorskip("neat")
pytest.importorskip("torch")


class TestSpecialistsTab:
    """Made-up runs; starting a process is replaced by a note."""

    @staticmethod
    def c_Runs(folder: Path) -> Path:
        """Four finished specialists and the joined network; the smaller one is under way."""
        try:
            runs = folder / "runs"
            store = EvolutionRunStore(runs)
            runs.mkdir()
            special, parts = SpecialistRound(store, folder), Joined.c_Parts(folder)
            special.m_plan(5.0)
            whole = SpecialistJoiner.s_Join(parts, Joined.SETTING, np.zeros(10))
            round_folder = Path(special.m_specialists()[0]["folder"]).parent
            shown = {SpecialistRound.s_Name(kind): part for kind, part in parts.items()}
            for place, (name, genome) in enumerate(
                {**shown, "joined": whole, "small": parts[VoiceKind.SPEECH]}.items()
            ):
                run, good = round_folder / name, 0.96 - 0.02 * place
                facts = {
                    "opening_error": 1.0 - good, "noise": 0.1, "open_noise": 1.0 - good,
                    "open_speech": good, "open_whisper": good, "open_singing": good,
                    "whisper_apart": good, "singing_apart": good, "kinds": [good] * 3,
                    "neurons": len(genome.nodes) - 14, "links": len(genome.connections),
                }
                state = "running" if name == "small" else "finished"
                EvolutionRunFolder(run).m_write_status(state=state, kind="hybrid", facts=facts)
                Formant_Store_Evolved(run, genome, (np.zeros(K.BAND_COUNT), np.ones(K.BAND_COUNT)),
                                      0.1, {"kind": "hybrid", "dev_auc": good})
                record = {"generation": 3, "best_dev_loss": 0.1, "dev_loss": 0.1}
                (run / "history.jsonl").write_text(json.dumps(record) + "\n", encoding="utf-8")
            exam = {"right": 0.953, "own": 0.94, "reached": True,
                    "refused": {"none": 0.99, "whisper": 0.95, "singing": None}}
            (round_folder / "speech" / "exam.json").write_text(json.dumps(exam), encoding="utf-8")
            return runs
        except Exception:
            raise
        finally:
            pass


    def test_page_shows_and_starts(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Every card has its number; Start refuses nonsense and the other kind of training."""
        try:
            runs = self.c_Runs(tmp_path)
            leader = tmp_path / "leader.pkl"
            leader.write_bytes(pickle.dumps((0.1, None)))
            module = "tools.vad_training.specialist_round.specialist_round."
            started, said, seen = [], [], []
            monkeypatch.setattr(module + "Queue_Spawn", lambda *part: started.append(part))
            monkeypatch.setattr(module + "ChampionSeeder.m_find", lambda *_: {
                "name": "NEAT 1", "file": str(leader), "rating": 0.8})
            app = EvolutionMonitorApp()

            def Visit() -> bool:
                """Walk through the page."""
                seen.append(app.m_show_tab(MonitorPages.SPECIALISTS))
                pages: Any = app
                tab = pages._EvolutionMonitorApp__m_all.m_specialists
                part = "_SpecialistsTab__m_"
                rows = getattr(tab, part + "rows")
                seen.append([row["name"] for row in rows] == [
                    "Speech", "Whisper", "Singing", "Noise", "Joined, complete", "Joined, smaller"])
                seen.append(rows[0]["rating"] == 0.953 and "target reached" in rows[0]["ended"])
                note = getattr(tab, part + "note")
                seen.append("refuses noise 99%, whisper 95%" in note.cget("text"))
                for place in range(6):
                    seen.append(tab.m_pick(place) and note.cget("text") != "")
                monkeypatch.setattr(tab, part + "on_message", said.append)
                entry = getattr(tab, part + "minutes")
                entry.delete(0, "end")
                entry.insert(0, "soon")
                seen.append(not tab.m_press() and "'soon'" in said[-1])
                entry.delete(0, "end")
                entry.insert(0, "7")
                Queue_Beat(runs / TrainingRunQueue.STATE_FILE)
                seen.append(not tab.m_press() and said[-1] == SpecialistRound.BUSY)
                (runs / TrainingRunQueue.STATE_FILE).unlink()
                seen.append(tab.m_press() and len(started) == 1)
                button = getattr(tab, part + "go")
                seen.append(button.cget("text") == SpecialistsTab.STOP)
                pages._EvolutionMonitorApp__m_press_go()
                status = pages._EvolutionMonitorApp__m_status.cget("text")
                seen.append(status == EvolutionMonitorApp.OTHERS)
                seen.append(tab.m_press())  # stops
                seen.append((runs / "specialists" / TrainingRunQueue.STOP_FILE).is_file())
                return True

            real, spawned = subprocess.Popen, []

            def Popen(command: Any, *more: Any, **named: Any) -> Any:
                """No training process may start in this test."""
                if any("formant_training_cli" in str(part) for part in command):
                    spawned.append(command)
                    raise OSError("not in a test")
                return real(command, *more, **named)

            monkeypatch.setattr(subprocess, "Popen", Popen)
            assert Window.c_Open(runs, monkeypatch, Visit, app)
            assert len(seen) == 17 and all(seen), seen
            assert not spawned
        except Exception:
            raise
        finally:
            pass


    def test_empty_page(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Before the first round there are no cards, and nothing is written."""
        try:
            runs, app, seen = tmp_path / "runs", EvolutionMonitorApp(), []

            def Visit() -> bool:
                """Look at the page once."""
                seen.append(app.m_show_tab(MonitorPages.SPECIALISTS))
                return True

            assert Window.c_Open(runs, monkeypatch, Visit, app)
            assert seen == [True] and not (runs / "specialists").exists()
        except Exception:
            raise
        finally:
            pass
