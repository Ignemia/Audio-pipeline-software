"""The designer in the real window: table, fields, rounds, its button and its refusals."""

import json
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
from tools.vad_training.network_canvas.utils import Network_From_Model
from tools.vad_training.program_library import ProgramLibrary
from tools.vad_training.progress_chart import ProgressChart
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialists_tab import SpecialistsTab
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat

pytest.importorskip("customtkinter")
pytest.importorskip("neat")
pytest.importorskip("torch")


class TestSpecialistsTab:
    """Made-up runs; starting a process is replaced by a note."""

    @staticmethod
    def c_Runs(folder: Path) -> Path:
        """The standard program: round 1 is complete, in round 2 speech is done, two train."""
        try:
            runs = folder / "runs"
            runs.mkdir()
            special = SpecialistRound(EvolutionRunStore(runs), folder)
            parts = Joined.c_Parts(folder)
            program = ProgramLibrary.s_Standard(ProgramLibrary.STANDARD)
            root, genome = special.m_plan(program), parts[VoiceKind.SPEECH]
            places = [(column, 1, 0.7) for column in program.SOUNDS]
            places += [("speech", 2, 0.79), ("whisper", 2, 0.76), ("singing", 2, 0.78)]
            for column, number, right in places:
                home = StepFolder.s_Of(root, column, number)
                home.m_order(dict(program.m_rounds()[number - 1])[column])
                done = number == 1 or column == "speech"
                facts = {
                    "opening_error": 1.0 - right, "noise": 0.1, "open_noise": 0.4,
                    "open_speech": right, "open_others": 0.2, "open_whisper": None,
                    "open_singing": None, "whisper_apart": None, "singing_apart": None,
                    "kinds": [None] * 3, "neurons": len(genome.nodes) - 14,
                    "links": len(genome.connections),
                }
                kind = "neat" if number == 1 else "hybrid"
                EvolutionRunFolder(home.m_path).m_write_status(
                    state="finished" if done else "running", kind=kind, facts=facts,
                    trained_seconds=1200.0 if done else 700.0, budget_seconds=1200.0)
                Formant_Store_Evolved(
                    home.m_path, genome, (np.zeros(K.BAND_COUNT), np.ones(K.BAND_COUNT)), 0.1,
                    {"kind": kind, "dev_auc": right})
                name = "best_auc" if number == 1 else "dev_auc"
                (home.m_path / "history.jsonl").write_text("".join(json.dumps({
                    "generation": turn, "best_dev_loss": 0.5, "dev_loss": 0.5, "nodes": 30,
                    "links": 90, name: round(right - 0.12 * 0.8**turn, 4),
                }) + "\n" for turn in range(30)), encoding="utf-8")
                if done:
                    home.m_finish(right=right, better=True)
            return runs
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Tab(app: Any) -> Any:
        """Return the page's object."""
        try:
            return app._EvolutionMonitorApp__m_all.m_specialists
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Part(owner: Any, name: str) -> Any:
        """Return a private part."""
        try:
            return getattr(owner, f"_{type(owner).__name__}__m_{name}")
        except Exception:
            raise
        finally:
            pass

    PATIENCE_MS: int = 20000  # on a busy computer the window takes seconds to appear

    def m_visit(self, runs: Path, patch: pytest.MonkeyPatch, visit: Any) -> list[Any]:
        """Open the window on this page and call visit; no training process may start."""
        try:
            real, app, seen = subprocess.Popen, EvolutionMonitorApp(), []

            def Popen(command: Any, *more: Any, **named: Any) -> Any:
                """Refuse training processes."""
                assert not any("formant_training_cli" in str(part) for part in command)
                return real(command, *more, **named)

            def Walk() -> bool:
                """Show the page first; errors are for the test, not for the event loop."""
                try:
                    assert app.m_show_tab(MonitorPages.SPECIALISTS)
                    visit(app, self.c_Tab(app))
                    seen.append(True)
                except Exception as exc:
                    seen.append(exc)
                finally:
                    app.m_window.after(50, app.m_window.destroy)
                return True

            patch.setattr(subprocess, "Popen", Popen)
            assert Window.c_Open(runs, patch, Walk, app, self.PATIENCE_MS)
            if seen != [True]:
                raise seen[0]
            return seen
        except Exception:
            raise
        finally:
            pass

    def test_shows_a_program_at_work(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Every cell says how its step stands; the picked one has curve, list and words."""
        try:
            def Visit(_: Any, tab: Any) -> None:
                """Read the table."""
                table, progress = self.c_Part(tab, "table"), self.c_Part(tab, "progress")
                cells = self.c_Part(table, "cells")

                def Words(place: int, column: str) -> str:
                    """Return the lower line of a cell."""
                    return self.c_Part(cells[place][column], "words").cget("text")

                assert len(cells) == 3
                assert Words(0, "noise") == "done \u00b7 70.0% right"
                assert Words(1, "whisper") == "gen. 30 \u00b7 76.0% right"
                assert Words(1, "noise") == Words(2, "joined") == "waits"
                states = [label.cget("text") for _, label in self.c_Part(table, "labels")]
                assert states == ["done", "training, 1 of 2", "waits"]
                assert self.c_Part(tab, "go").cget("text") == SpecialistsTab.GO_ON
                assert "Round 2 of 4" in self.c_Part(tab, "time").cget("text")
                assert tab.m_pick(1, "singing")
                assert "noise refused 60%" in self.c_Part(progress, "note").cget("text")
                lines = self.c_Part(progress, "lines")
                assert [label.cget("text") for label in lines[1]] == ["30", "78.0", "16", "90"]
                curve = self.c_Part(self.c_Part(progress, "chart"), "steps")
                assert [len(step["values"]) for step in curve] == [30, 30, 0, 0]
                assert tab.m_pick(2, "small") and tab.m_pick(0, "speech")

            self.m_visit(self.c_Runs(tmp_path), monkeypatch, Visit)
        except Exception:
            raise
        finally:
            pass

    def test_edits_a_program(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Fields, new steps and whole rounds; nonsense is refused in words and put back."""
        try:
            runs = tmp_path / "runs"

            def Visit(_: Any, tab: Any) -> None:
                """Change everything once."""
                editor, said = self.c_Part(tab, "editor"), []
                entries, note = self.c_Part(editor, "entries"), self.c_Part(editor, "note")
                monkeypatch.setattr(tab, "_SpecialistsTab__m_on_message", said.append)
                assert tab.m_pick(0, "singing")
                for name, value in (("minutes", "7,5"), ("until", "92.5"), ("place", "2"),
                                    ("lookback", "200"), ("own", "70"), ("sure", "85"),
                                    ("repeat", "3"), ("method", "GRU"), ("fresh", "new networks")):
                    assert editor.m_set(name, value), (name, note.cget("text"))
                program = self.c_Part(tab, "program")
                step, plan = program.m_rows[0]["singing"], program.m_sounds["singing"]
                assert (step.m_minutes, step.m_until, step.m_place) == (7.5, 92.5, 2)
                assert step.m_fresh and step.m_method.value == "gru"
                assert plan.m_lookback == 200.0 and plan.m_own == 0.7
                assert abs(plan.m_others - 0.3) < 1e-9
                assert program.m_repeats[0] == 3 and program.m_sure == 0.85
                for name, value, word in (("minutes", "soon", "'soon'"), ("own", "95", "must be"),
                                          ("lookback", "9999", "2000"), ("place", "1.5", "whole")):
                    before = entries[name].get()
                    assert not editor.m_set(name, value) and word in note.cget("text")
                    assert entries[name].get() == before
                rows = len(program.m_rows)
                for action, count in (("add", 1), ("copy", 2), ("up", 2), ("down", 2),
                                      ("remove", 1)):
                    assert tab.m_rows(action)
                    assert len(self.c_Part(tab, "program").m_rows) == rows + count, action
                assert tab.m_pick(1, "joined") and tab.m_remove() and not tab.m_remove()
                field = self.c_Part(tab, "name")
                field.delete(0, "end")
                field.insert(0, "mine")
                assert tab.m_save() and "mine" in said[-1]
                assert tab.m_open(ProgramLibrary.SHORT) and tab.m_open("mine")
                assert self.c_Part(tab, "program").m_sure == 0.85
                assert not tab.m_open("nobody")

            self.m_visit(runs, monkeypatch, Visit)
        except Exception:
            raise
        finally:
            pass

    def test_button(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Refused while the rounds train; then it starts once, and the button stops it."""
        try:
            runs, started, said = self.c_Runs(tmp_path), [], []
            monkeypatch.setattr(
                "tools.vad_training.specialist_round.specialist_round.Queue_Spawn",
                lambda *part: started.append(part))

            def Visit(app: Any, tab: Any) -> None:
                """Press it."""
                monkeypatch.setattr(tab, "_SpecialistsTab__m_on_message", said.append)
                Queue_Beat(runs / TrainingRunQueue.STATE_FILE)
                assert not tab.m_press() and said[-1] == SpecialistRound.BUSY
                (runs / TrainingRunQueue.STATE_FILE).unlink()
                assert tab.m_press() and len(started) == 1
                assert self.c_Part(tab, "go").cget("text") == SpecialistsTab.STOP
                editor = self.c_Part(tab, "editor")
                assert tab.m_pick(0, "speech") and not editor.m_set("lookback", "100")
                assert "hear something else" in said[-1]
                assert tab.m_pick(2, "speech") and editor.m_set("minutes", "35")
                folder = runs / "specialists/round1"
                kept = StepFolder.s_Program(folder)
                assert kept is not None and kept.m_rows[2]["speech"].m_minutes == 35.0
                app._EvolutionMonitorApp__m_press_go()
                status = app._EvolutionMonitorApp__m_status.cget("text")
                assert status == EvolutionMonitorApp.OTHERS
                assert tab.m_press()
                assert (runs / "specialists" / TrainingRunQueue.STOP_FILE).is_file()
                told = EvolutionRunFolder(folder / "whisper/step2").m_take_commands()
                assert [command for command, _ in told] == [EvolutionRunFolder.STOP]

            self.m_visit(runs, monkeypatch, Visit)
        except Exception:
            raise
        finally:
            pass

    def test_lookback_inputs_have_names(self) -> None:
        """Only those in use are drawn, with band, meaning and time."""
        try:
            model = {"inputs": 48, "outputs": 1, "layers": [0], "leak": [1.0], "bias": [0.0],
                     "links": [[0, 2, 1.0], [0, 16, 1.0], [0, 33, 1.0]], "gates": [],
                     "lookback_ms": [400.0]}
            names = [node["name"] for node in Network_From_Model(model)["nodes"] if node["id"] < 0]
            assert len(names) == 18 and names[-2:] == [
                "100-200 Hz average 400 ms", "200-300 Hz movement 400 ms"]
        except Exception:
            raise
        finally:
            pass

    def test_curve_places(self) -> None:
        """A step is as wide as its minutes; one half done fills half of it."""
        try:
            steps = [{"minutes": 10.0, "used": 1.0, "values": [0.5, 1.0]},
                     {"minutes": 30.0, "used": 0.5, "values": [0.75]}]
            begins, spots, low = ProgressChart.s_Spots(steps, 0.0, 400.0, 0.0, 100.0)
            assert begins == [0.0, 100.0] and low == 0.5
            assert spots == [(50.0, 100.0), (100.0, 0.0), (250.0, 50.0)]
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
                app.m_window.after(50, app.m_window.destroy)
                return True

            assert Window.c_Open(runs, monkeypatch, Visit, app, self.PATIENCE_MS)
            assert seen == [True] and not (runs / "specialists").exists()
        except Exception:
            raise
        finally:
            pass
