"""Taking back what was set in the specialists' window, and doing it again."""

from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.change_history import ChangeHistory
from tools.vad_training.gpu_priority import GpuPriority
from tools.vad_training.point_scheme import PointScheme
from tools.vad_training.program_library import ProgramLibrary
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.stage_pause import StagePause
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat
from tools.vad_training.training_settings import TrainingSettings


class TestUndo:
    """Every kind of change, the last five of them."""

    def test_history(self) -> None:
        """Five steps, both ways; a new change ends doing again, others' changes are no step."""
        try:
            history = ChangeHistory({"a": 0, "b": 0})
            assert not history.m_look({"a": 0, "b": 0}) and history.m_next(True) == {}
            assert not history.m_look({"a": 0, "b": 5}, ("b",)), "not by the user"
            for value in range(1, 8):
                assert history.m_look({"a": value, "b": 5}, ("b",))
            assert history.m_count(True) == ChangeHistory.MOST == 5
            for value in (6, 5, 4, 3, 2):
                assert history.m_next(True) == {"a": value}
                assert history.m_move(True, {"a": value, "b": 5})
            assert not history.m_next(True) and not history.m_move(True, {"a": 2, "b": 5})
            assert history.m_next(False) == {"a": 3} and history.m_move(False, {"a": 3, "b": 5})
            assert not history.m_look({"a": 3, "b": 5}) and history.m_count(False) == 4
            assert not history.m_move(False, {"a": 3, "b": 5}, False), "what is refused is gone"
            assert history.m_count(False) == 3 and history.m_count(True) == 1
            assert history.m_look({"a": 9, "b": 5}) and history.m_count(False) == 0
        except Exception:
            raise
        finally:
            pass

    def test_settings(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Files and fields have the old values again, then the new ones."""
        try:
            for name in ("c_Stage", "c_Whole"):
                monkeypatch.setattr(ShownSchemes, name, PointScheme())
            runs = Studio.c_Runs(tmp_path)
            root = runs / "specialists"

            def Visit(app: Any, page: Any) -> None:
                """Change one after the other, go back and forward."""
                undo, population = app.m_undo, page.m_methods.m_fields["population"]
                first, shares = population.get(), GpuPriority(root).m_shares()
                assert not undo.m_go(True) and "nothing" in app.m_status.cget("text")
                scenes = page.m_mixes.m_scenes["whisper"]

                def Mix() -> bool:
                    """Type a number of scenes."""
                    scenes.delete(0, "end")
                    scenes.insert(0, "500")
                    return page.m_mixes.m_count("whisper")

                def Keep() -> bool:
                    """Use the switch."""
                    page.m_keep.deselect()
                    return page.m_change_keep()

                panel = page.m_rating
                assert panel.m_pick("In its stage")
                for change in (
                    Keep, lambda: page.m_methods.m_set("population", "888"), Mix,
                    lambda: page.m_priority.m_slide("speech", 40.0) and page.m_priority.m_release(),
                    lambda: panel.m_curve.m_add(0.3),
                    lambda: page.m_methods.m_set(StudioSettings.RANDOM, "40"),
                ):
                    assert change()
                    app.m_window.event_generate("<ButtonRelease-1>")
                    app.m_window.update()
                assert undo.m_history.m_count(True) == 5, "the switch is forgotten"
                for _ in range(5):
                    assert undo.m_go(True) and "Undone" in app.m_status.cget("text")
                assert not undo.m_go(True) and undo.m_buttons[True].cget("state") == "disabled"
                settings = StudioSettings(root)
                assert settings.m_get(StudioSettings.RANDOM) == 50.0 and population.get() == first
                assert not settings.m_get(StudioSettings.KEEP) and not page.m_keep.get()
                assert settings.m_scheme("stage") == PointScheme() == panel.m_scheme("stage")
                assert len(panel.m_curve.m_curve.m_points) == 8 and scenes.get() == "all"
                assert GpuPriority(root).m_shares() == shares
                assert page.m_methods.m_fields[StudioSettings.RANDOM].get() == "50"
                for _ in range(5):
                    assert undo.m_go(False)
                assert not undo.m_go(False)
                settings = StudioSettings(root)
                assert settings.m_get(StudioSettings.RANDOM) == 40.0 and scenes.get() == "500"
                assert TrainingSettings.s_Load(root, "neat").m_get("population") == 888.0
                assert len(settings.m_scheme("stage").m_curve.m_points) == 9
                assert GpuPriority(root).m_shares()["speech"] == 40.0

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
        except Exception:
            raise
        finally:
            pass

    def test_program(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """The program that is played changes with it; another one only shown does not touch it."""
        try:
            runs = Studio.c_Runs(tmp_path)
            root = runs / "specialists"

            def Played() -> dict[str, Any]:
                """Return the program of the round."""
                program = StepFolder.s_Program(next(root.glob("round*")))
                assert program is not None
                return program.m_to_dict()

            def Visit(app: Any, tab: Any) -> None:
                """Edit, open another, save, and take it all back."""
                undo, before = app.m_undo, Played()
                assert tab.m_pick(2, "singing") and tab.m_remove() and undo.m_look()
                changed = Played()
                assert changed != before
                assert tab.m_open(ProgramLibrary.SHORT) and undo.m_look()
                name = Studio.c_Part(tab, "name")
                name.delete(0, "end")
                name.insert(0, "mine")
                assert tab.m_save() and undo.m_look()
                saved = root / ProgramLibrary.FOLDER / "mine.json"
                assert saved.is_file() and undo.m_go(True) and not saved.is_file()
                assert name.get() == ProgramLibrary.SHORT and Played() == changed
                assert undo.m_go(True) and name.get() == ProgramLibrary.STANDARD
                assert Played() == changed and undo.m_go(True) and Played() == before
                for _ in range(3):
                    assert undo.m_go(False)
                assert saved.is_file() and Played() == changed and name.get() == "mine"
                tab.m_set_runners("1")
                assert undo.m_look() and undo.m_go(True) and tab.m_choice()[1] == "3"

            assert Studio().m_visit(runs, monkeypatch, Visit)
        except Exception:
            raise
        finally:
            pass

    def test_while_it_trains(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Drafts come back, the end of a pause is no change, and nothing is stopped."""
        try:
            runs = Studio.c_Runs(tmp_path)
            root = runs / "specialists"

            def Visit(app: Any, page: Any) -> None:
                """Two drafts, a favourite and a pause."""
                Queue_Beat(root / TrainingRunQueue.STATE_FILE)
                undo, panel = app.m_undo, page.m_rating
                assert app.m_refresh() and panel.m_pick("In its stage")
                stored = StudioSettings(root).m_scheme("stage")
                for value in (3000.0, 2000.0):
                    assert panel.m_split.m_slide("own", value) and panel.m_split.m_release()
                    assert undo.m_look()
                assert undo.m_go(True) and panel.m_split.m_values["own"] == 3000.0
                assert undo.m_go(True) and not panel.m_draft
                assert undo.m_go(False) and panel.m_draft
                assert app.m_forget() and undo.m_go(True) and panel.m_draft, "discarded"
                assert StudioSettings(root).m_scheme("stage") == stored
                GpuPriority(root).m_toggle("noise")
                assert undo.m_look() and undo.m_go(True) and GpuPriority(root).m_get() == ""
                assert undo.m_go(False) and GpuPriority(root).m_get() == "noise"
                app.m_pause.select()
                assert app.m_change_pause() and StagePause(root).m_asked() == 2
                assert undo.m_go(True) and not StagePause(root).m_asked()
                assert undo.m_go(False) and StagePause(root).m_asked() == 2
                count = undo.m_history.m_count(True)
                assert StagePause(root).m_finish() and not undo.m_look()
                assert undo.m_history.m_count(True) == count

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
        except Exception:
            raise
        finally:
            pass

    def test_settings_of_others_stay(self, tmp_path: Path) -> None:
        """Start over writes the same file as the window: neither undoes the other."""
        try:
            window = StudioSettings(tmp_path)
            assert StudioSettings(tmp_path).m_set(StudioSettings.NORMAL, False)
            assert window.m_set(StudioSettings.RANDOM, 40.0)
            again = StudioSettings(tmp_path)
            assert not again.m_get(StudioSettings.NORMAL)
            assert again.m_get(StudioSettings.RANDOM) == 40.0
        except Exception:
            raise
        finally:
            pass
