"""The specialists' application in the real window: stages, models, general settings, its button."""

import json
import pickle
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from tests.test_tools.test_automatic_view import TestAutomaticView as Window
from tests.test_tools.test_specialist_joiner import TestSpecialistJoiner as Joined
from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tools.vad_training.candidate_log import CandidateLog
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_monitor_app import EvolutionMonitorApp
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_gradient_trainer.utils import Formant_Store_Evolved
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.generation_leader import GenerationLeader
from tools.vad_training.monitor_pages import MonitorPages
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.program_library import ProgramLibrary
from tools.vad_training.scene_mix import SceneMix
from tools.vad_training.sound_trainer import SoundTrainer
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_editor import StepEditor
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat
from tools.vad_training.training_settings import TrainingSettings

pytest.importorskip("customtkinter")
pytest.importorskip("neat")
pytest.importorskip("torch")


class TestSpecialistStudio:
    """Made-up runs; starting a process is replaced by a note."""

    PATIENCE_MS: int = 20000  # on a busy computer the window takes seconds to appear
    PLACES: tuple[tuple[str, int, int, float], ...] = (
        ("speech", 1, 1, 0.76), ("whisper", 1, 1, 0.66), ("whisper", 1, 2, 0.75),
        ("singing", 1, 1, 0.75), ("noise", 1, 1, 0.77),
        ("speech", 2, 1, 0.86), ("whisper", 2, 1, 0.79), ("singing", 2, 1, 0.78),
    )

    @staticmethod
    def c_Store(path: Path, genome: Any, kind: str, right: float) -> dict[str, Any]:
        """Write what a training leaves behind; returns the facts."""
        try:
            path.mkdir(parents=True, exist_ok=True)
            scale = (np.zeros(K.BAND_COUNT), np.ones(K.BAND_COUNT))
            Formant_Store_Evolved(path, genome, scale, 0.1, {"kind": kind, "dev_auc": right})
            (path / EvolutionRunFolder.FRONT_RUNNER).write_bytes(pickle.dumps((0.1, genome)))
            return {
                "opening_error": 1.0 - right, "noise": 0.1, "open_noise": 0.4, "open_speech": right,
                "open_others": 0.2, "open_whisper": None, "open_singing": None,
                "whisper_apart": None, "singing_apart": None, "kinds": [None] * 3,
                "neurons": len(genome.nodes) - 14, "links": len(genome.connections),
            }
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Runs(cls, folder: Path) -> Path:
        """The standard program: stage 1 is over, in stage 2 speech is there and two train."""
        try:
            runs = folder / "runs"
            runs.mkdir()
            special = SpecialistRound(EvolutionRunStore(runs), folder)
            genome = Joined.c_Parts(folder)[VoiceKind.SPEECH]
            program = ProgramLibrary.s_Standard(ProgramLibrary.STANDARD)
            root = special.m_plan(program)
            for column, stage, turn, right in cls.PLACES:
                home = StepFolder.s_Of(root, column, stage, turn)
                home.m_order(program.m_rows[stage - 1][column])
                done, kind = stage == 1 or column == "speech", ("neat", "hybrid")[stage - 1]
                facts = cls.c_Store(home.m_path, genome, kind, right)
                EvolutionRunFolder(home.m_path).m_write_status(
                    state="finished" if done else "running", kind=kind, facts=facts,
                    trained_seconds=1200.0 if done else 700.0, budget_seconds=1200.0)
                name = "best_auc" if stage == 1 else "dev_auc"
                (home.m_path / "history.jsonl").write_text("".join(json.dumps({
                    "generation": number, "best_dev_loss": 0.5, "dev_loss": 0.5, "nodes": 30,
                    "links": 90, "facts": facts, name: round(right - 0.12 * 0.8**number, 4),
                }) + "\n" for number in range(30)), encoding="utf-8")
                if done:
                    home.m_finish(right=right, better=True)
                    cls.c_Store(root / column, genome, kind, right)
                    EvolutionRunFolder(root / column).m_write_status(kind=kind, facts=facts)
            return runs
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

    def m_visit(
        self, runs: Path, patch: pytest.MonkeyPatch, visit: Any, page: str = SpecialistStudio.STAGES
    ) -> bool:
        """Open the window on a page and call visit; no training process may start."""
        try:
            real, app, seen = subprocess.Popen, SpecialistStudio(), []

            def Popen(command: Any, *more: Any, **named: Any) -> Any:
                """Refuse training processes."""
                assert not any("formant_training_cli" in str(part) for part in command)
                return real(command, *more, **named)

            def Walk() -> bool:
                """Show the page first; errors are for the test, not for the event loop."""
                try:
                    assert app.m_show_tab(page)
                    visit(app, app.m_pages[page])
                    seen.append(True)
                except Exception as exc:
                    seen.append(exc)
                finally:
                    app.m_window.after(50, app.m_window.destroy)
                return True

            patch.setattr(subprocess, "Popen", Popen)
            whole: Any = app
            assert Window.c_Open(runs, patch, Walk, whole, self.PATIENCE_MS)
            if seen != [True]:
                raise seen[0]
            return True
        except Exception:
            raise
        finally:
            pass

    def test_shows_a_program_at_work(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Every cell says which round it is in and how far its goal is away."""
        try:
            def Visit(app: Any, tab: Any) -> None:
                """Read the table."""
                table, editor = self.c_Part(tab, "table"), self.c_Part(tab, "editor")
                cells = self.c_Part(table, "cells")

                def Words(place: int, column: str) -> str:
                    """Return the lower line of a cell."""
                    return self.c_Part(cells[place][column], "words").cget("text")

                assert len(cells) == 3
                assert Words(0, "whisper") == "reached in round 2"
                assert Words(0, "speech") == "reached in round 1"
                assert Words(1, "speech") == "reached in round 1"
                assert Words(1, "whisper") == "round 1 \u00b7 right 79 of 85 %"
                assert Words(1, "noise") == "right 77 of 85 %"
                states = [label.cget("text") for _, label in self.c_Part(table, "labels")]
                assert states == ["done", "training", "waits"]
                assert app.m_go.cget("text") == SpecialistStudio.GO_ON
                assert tab.m_pick(1, "singing")
                notes = self.c_Part(editor.m_sheets[1], "notes")
                assert notes["goal_right"].cget("text") == "now 78.0"
                assert notes["goal_noise"].cget("text") == "now 60.0"
                assert tab.m_pick(2, "small") and "goal_size" in editor.m_sheets[1].m_fields
                assert tab.m_pick(2, "joined") and tab.m_pick(0, "noise")
                assert "goal_noise" not in editor.m_sheets[1].m_fields

            self.m_visit(self.c_Runs(tmp_path), monkeypatch, Visit)
        except Exception:
            raise
        finally:
            pass

    def test_edits_a_program(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Fields, goals, new steps and whole stages; nonsense is refused and put back."""
        try:
            runs = tmp_path / "runs"

            def Visit(_: Any, tab: Any) -> None:
                """Change everything once."""
                editor, said = self.c_Part(tab, "editor"), []
                monkeypatch.setattr(tab, "_StagesPage__m_on_message", said.append)
                assert tab.m_pick(0, "singing")

                def Set(name: str, value: str) -> str:
                    """Type a value; returns what is said about it."""
                    sheet = next(one for one in editor.m_sheets if name in one.m_fields)
                    done = sheet.m_set(name, value)
                    text = str(sheet.m_problem.cget("text"))
                    assert done == (not text), (name, text)
                    return text

                for name, value in (("minutes", "7,5"), ("goal_right", "92.5"), ("goal_own", "80"),
                                    ("most", "6"), ("place", "2"), ("lookback", "200"),
                                    ("sure", "85"), ("method", "GRU"), ("fresh", StepEditor.FRESH)):
                    assert Set(name, value) == "", name
                assert editor.m_counts.m_slide("own", 70.4) and editor.m_counts.m_release()
                program = self.c_Part(tab, "program")
                step, plan = program.m_rows[0]["singing"], program.m_sounds["singing"]
                assert (step.m_minutes, step.m_place, step.m_most) == (7.5, 2, 6)
                assert step.m_goals.m_asked() == {"right": 92.5, "own": 80.0}
                assert step.m_fresh and step.m_method == M.GRU
                assert plan.m_lookback == 200.0 and plan.m_own == 0.7 and program.m_sure == 0.85
                assert 0.0 < plan.m_others < 0.3
                for name, value, word in (("minutes", "soon", "'soon'"),
                                          ("lookback", "9999", "2000"), ("place", "1.5", "whole"),
                                          ("goal_own", "140", "100")):
                    sheet = next(one for one in editor.m_sheets if name in one.m_fields)
                    before = sheet.m_fields[name].get()
                    assert word in Set(name, value) and sheet.m_fields[name].get() == before
                assert editor.m_same()
                rows = self.c_Part(tab, "program").m_rows
                assert rows[0]["noise"].m_goals.m_asked() == {"right": 92.5, "own": 80.0}
                for action, count in (("add", 1), ("copy", 2), ("up", 2), ("down", 2),
                                      ("remove", 1)):
                    assert tab.m_rows(action)
                    assert len(self.c_Part(tab, "program").m_rows) == 3 + count, action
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
            runs, started = self.c_Runs(tmp_path), []
            monkeypatch.setattr(
                "tools.vad_training.specialist_round.specialist_round.Queue_Spawn",
                lambda *part: started.append(part))

            def Visit(app: Any, tab: Any) -> None:
                """Press it."""
                Queue_Beat(runs / TrainingRunQueue.STATE_FILE)
                assert not app.m_press() and app.m_status.cget("text") == SpecialistRound.BUSY
                (runs / TrainingRunQueue.STATE_FILE).unlink()
                assert app.m_press() and len(started) == 1
                assert app.m_go.cget("text") == SpecialistStudio.STOP
                sheets = self.c_Part(tab, "editor").m_sheets
                assert tab.m_pick(0, "speech") and not sheets[2].m_set("lookback", "100")
                assert "hear something else" in sheets[2].m_problem.cget("text")
                assert tab.m_pick(1, "whisper") and sheets[1].m_set("goal_right", "78.5")
                assert tab.m_pick(2, "speech") and sheets[0].m_set("minutes", "35")
                folder = runs / "specialists/round1"
                kept = StepFolder.s_Program(folder)
                assert kept is not None and kept.m_rows[2]["speech"].m_minutes == 35.0
                assert kept.m_rows[1]["whisper"].m_goals.m_right == 78.5, "while it trains"
                assert app.m_press()
                assert (runs / "specialists" / TrainingRunQueue.STOP_FILE).is_file()
                told = EvolutionRunFolder(folder / "whisper/stage2-1").m_take_commands()
                assert [command for command, _ in told] == [EvolutionRunFolder.STOP]

            self.m_visit(runs, monkeypatch, Visit)
        except Exception:
            raise
        finally:
            pass

    def test_models_can_be_browsed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Front runner, old rounds, winners of generations, and any network of a population."""
        try:
            runs = self.c_Runs(tmp_path)
            root = runs / "specialists"
            genome = Joined.c_Parts(tmp_path)[VoiceKind.SPEECH]
            old = root / "round0/noise"  # from before there were programs
            facts = self.c_Store(old, genome, "neat", 0.7)
            EvolutionRunFolder(old).m_write_status(kind="neat", facts=facts)
            (old / EvolutionRunStore.HISTORY_FILE).write_text(
                json.dumps({"generation": 0, "best_dev_loss": 0.4, "dev_loss": 0.4}) + "\n",
                encoding="utf-8")
            home = StepFolder.s_Of(root / "round1", "whisper", 1, 1).m_path
            (home / PopulationLog.KEEP_ALL).touch()
            genome.key, genome.fitness = 5, -0.5
            assert PopulationLog(home).m_write(0, [genome], {"parents": {}})
            assert all(EvolutionRunFolder(home).m_save_winner(at, genome) for at in (3, 29))

            def Visit(app: Any, page: Any) -> None:
                """Look at everything once."""
                title = self.c_Part(page, "title")
                assert page.m_open("whisper")
                assert title.cget("text").startswith("Whisper, stage 2")
                table = self.c_Part(page, "trainings").m_table
                keys = table.get_children()
                assert len(keys) == 2 + 1 + 3, "newest, front runner, program, three trainings"
                assert page.m_pick(page.FRONT) and "front runner" in title.cget("text")
                facts = self.c_Part(page, "facts").cget("text")
                assert "Right 75.0 %" in facts and "Refuses noise 60.0 %" in facts
                assert page.m_pick(str(home)) and "stage 1" in title.cget("text")
                assert self.c_Part(page, "network").m_widget.winfo_exists()
                steps = self.c_Part(self.c_Part(page, "progress"), "steps")
                assert [len(step["values"]) for step in steps] == [30, 30, 30]
                assert page.m_turn(page.WINNERS) and page.m_generation(3)
                assert "generation 3" in title.cget("text")
                assert self.c_Part(page, "switch").get() == "", "neither best is drawn"
                assert page.m_whose(page.GENERATION) and "best of" in title.cget("text")
                assert page.m_whose(page.RUNNER) and title.cget("text").endswith("its best")
                assert page.m_turn(page.POPULATION)
                ends = time.monotonic() + 10.0
                while "5" not in title.cget("text") and time.monotonic() < ends:
                    app.m_window.update()
                    page.m_refresh()
                    time.sleep(0.05)
                assert "5" in title.cget("text"), title.cget("text")
                assert page.m_open("noise", str(old)) and "only round" in title.cget("text")
                assert page.m_turn(page.PROGRESS)
                steps = self.c_Part(self.c_Part(page, "progress"), "steps")
                assert [step["name"] for step in steps] == ["NEAT"], "has a curve too"
                assert page.m_open("small") and title.cget("text") == ""
                card = self.c_Part(page, "cards")["speech"]
                assert self.c_Part(card, "value").cget("text") == "3,187 / 5,000"
                assert page.m_first("speech") and card.m_first.cget("text") == card.IS_FIRST
                assert page.m_first("speech") and not card.m_first.grid_info(), "it is idle"
                special = SpecialistRound(EvolutionRunStore(runs), tmp_path)
                assert special.m_plan(ProgramLibrary.s_Standard(ProgramLibrary.STANDARD))
                assert page.m_refresh() and self.c_Part(card, "value").cget("text") == "", "new"

            self.m_visit(runs, monkeypatch, Visit, SpecialistStudio.MODELS)
        except Exception:
            raise
        finally:
            pass

    def test_first_generation_shows_its_start(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Until a training has a network, the one it starts from is drawn, with its progress."""
        try:
            runs = self.c_Runs(tmp_path)
            special = SpecialistRound(EvolutionRunStore(runs), tmp_path)
            program = ProgramLibrary.s_Standard(ProgramLibrary.STANDARD)
            home = StepFolder.s_Of(special.m_plan(program), "speech", 1)
            home.m_order(program.m_rows[0]["speech"])
            link = EvolutionRunFolder(home.m_path)
            link.m_write_status(state="running", kind="neat", generation=0, population=4096,
                                batches=12, tested=4, batch_seconds=60.0)

            def Visit(_: Any, page: Any) -> None:
                """Look, then let the first generation end."""
                facts, canvas = self.c_Part(page, "facts"), self.c_Part(page, "network")
                drawn: list[Any] = []
                real = canvas.m_show
                monkeypatch.setattr(canvas, "m_show", lambda *view: (
                    drawn.append(view[0]), real(*view))[1])
                assert page.m_open("speech") and page.m_refresh() and page.m_refresh()
                title = self.c_Part(page, "title").cget("text")
                assert title.endswith("the network it starts from"), title
                assert len(drawn) == 1 and drawn[0] is not None, "drawn once"
                words = facts.cget("text")
                assert "4,096 networks" in words and "4 of 12 parts" in words
                # Tests that ran before change the random network, and its points by one.
                assert re.search(r"about 8 min.*program 1, 4,35\d / 5,000", words, re.S)
                assert page.m_whose(page.GENERATION) and "starts from" in self.c_Part(
                    page, "title").cget("text"), "nothing was tested yet"
                genome = Joined.c_Parts(tmp_path)[VoiceKind.SPEECH]
                leader = GenerationLeader(link, 0, 4096)
                assert leader.m_add([genome] * 4, np.array([0.5, 0.4, 0.6, 0.7]))
                assert page.m_refresh() and page.m_refresh()
                title = self.c_Part(page, "title").cget("text")
                assert title.endswith("best of generation 0"), title
                assert "Best of 4 networks tested so far, of 4,096" in facts.cget("text")
                assert len(drawn) == 3 and link.m_read_status()["candidates"][0] == 4
                assert page.m_whose(page.RUNNER)
                assert "starts from" in self.c_Part(page, "title").cget("text")

            self.m_visit(runs, monkeypatch, Visit, SpecialistStudio.MODELS)
        except Exception:
            raise
        finally:
            pass

    def test_every_gru_can_be_picked(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A GRU training lists its candidates; one of them is drawn; its copy is a line too."""
        try:
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            program = ProgramLibrary.s_Standard(ProgramLibrary.SHORT)
            program.m_rows[0]["singing"] = type(program.m_rows[0]["singing"])(M.GRU, 0.2)
            home = StepFolder.s_Of(special.m_plan(program), "singing", 1)
            home.m_order(program.m_rows[0]["singing"])
            assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
            count = len(CandidateLog(home.m_path).m_read())
            assert count >= 2 and (home.m_path / SoundTrainer.SMALL).is_dir()

            def Visit(_: Any, page: Any) -> None:
                """Pick the last one."""
                assert page.m_open("singing", str(home.m_path)) and page.m_turn(page.POPULATION)
                table = self.c_Part(page, "grus").m_table
                assert len(table.get_children()) == count
                assert self.c_Part(page, "grus").m_pick(str(count - 1))
                assert self.c_Part(page, "title").cget("text").startswith("GRU of generation")
                assert page.m_refresh(), "it stays drawn"
                assert page.m_pick(str(home.m_path / SoundTrainer.SMALL))

            self.m_visit(tmp_path / "runs", monkeypatch, Visit, SpecialistStudio.MODELS)
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_general_settings(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Numbers of the methods and the card, what is kept, and the mix of the scenes."""
        try:
            runs = tmp_path / "runs"
            runs.mkdir()
            Rounds.c_Scenes(runs)
            plan = TrainingSettings("neat")
            plan.m_change({"population": 777})
            plan.m_save(runs)

            def Visit(app: Any, page: Any) -> None:
                """Change one of each kind."""
                assert page.m_methods.m_fields["population"].get() == "777", "taken over"
                assert page.m_methods.m_set("population", "888")
                assert not page.m_methods.m_set("population", "8")
                assert page.m_method("GRU") and page.m_methods.m_set("generations", "7")
                assert page.m_card.m_set("card", "70") and not page.m_card.m_set("card", "700")
                page.m_keep.deselect()
                assert page.m_change_keep() and page.m_start.m_set(StudioSettings.RANDOM, "40")
                field, shares = page.m_mixes.m_scenes["whisper"], page.m_mixes.m_shares["whisper"]
                for text in ("5", "500"):
                    field.delete(0, "end")
                    field.insert(0, text)
                    assert page.m_mixes.m_count("whisper") == (text == "500")
                for name, share in (("noise", 20.0), ("speech", 20.0), ("singing", 10.0)):
                    assert shares.m_slide(name, share) and shares.m_lock(name)
                    shares.m_release()
                ends = time.monotonic() + 10.0
                while "are" not in self.c_Part(page, "prepared").cget("text") and (
                    time.monotonic() < ends
                ):
                    app.m_window.update()
                    page.m_refresh()
                    time.sleep(0.05)
                assert "16 scenes" in self.c_Part(page, "prepared").cget("text")

            self.m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
            root = runs / "specialists"
            assert TrainingSettings.s_Load(root, "neat").m_get("population") == 888.0
            assert TrainingSettings.s_Load(root, "gru").m_get("generations") == 7.0
            assert TrainingSettings.s_Load(runs, "neat").m_get("population") == 777.0
            assert json.loads((root / "round.json").read_text(encoding="utf-8"))["card"] == 70.0
            settings = StudioSettings(root)
            assert settings.m_mix("whisper") == SceneMix(20.0, 20.0, 50.0, 10.0, 500)
            assert [settings.m_get(name) for name in ("keep_all", "random_start")] == [False, 40.0]
        except Exception:
            raise
        finally:
            pass

    def test_base_window_has_no_specialists(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Their page is gone there, but both never train at the same time."""
        try:
            runs, seen = self.c_Runs(tmp_path), []
            app: Any = EvolutionMonitorApp()

            def Visit() -> bool:
                """Look at the tabs and press Start."""
                Queue_Beat(runs / "specialists" / TrainingRunQueue.STATE_FILE)
                app._EvolutionMonitorApp__m_press_go()
                seen.append(app._EvolutionMonitorApp__m_status.cget("text"))
                app.m_window.after(50, app.m_window.destroy)
                return True

            assert "Specialists" not in MonitorPages.s_Titles(["NEAT"])
            assert Window.c_Open(runs, monkeypatch, Visit, app, self.PATIENCE_MS)
            assert seen == [EvolutionMonitorApp.OTHERS]
        except Exception:
            raise
        finally:
            pass
