"""The trial with made-up trainings: it changes nothing, fits, and every control works."""

import hashlib
import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.support.desktop_script import DesktopScript
from tools.vad_training.goal_rewards import GoalRewards
from tools.vad_training.rating_panel import RatingPanel
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.studio_settings import StudioSettings
from tools.viewer_trial import ViewerTrial
from tools.viewer_trial.trial_meter import TrialMeter
from tools.viewer_trial.trial_practice import TrialPractice
from tools.viewer_trial.trial_source import TrialSource

for needed in ("dearpygui", "customtkinter", "neat", "torch"):
    pytest.importorskip(needed)
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


class TestViewerTrial:
    """The runs folder of the tests of today's window."""

    @staticmethod
    def c_Runs(folder: Path) -> Path:
        """Return made-up trainings with settings."""
        try:
            from tests.test_tools.test_specialist_studio import TestSpecialistStudio

            runs = TestSpecialistStudio.c_Runs(folder)
            StudioSettings(runs / SpecialistRound.FOLDER).m_set(StudioSettings.RANDOM, 40.0)
            return runs
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Prints(folder: Path) -> dict[str, tuple[str, int]]:
        """Return the content and the time of every file."""
        try:
            return {str(path): (hashlib.sha256(path.read_bytes()).hexdigest(),
                                path.stat().st_mtime_ns)
                    for path in sorted(folder.rglob("*")) if path.is_file()}
        except Exception:
            raise
        finally:
            pass

    def test_mouse_and_keys(self, tmp_path: Path) -> None:
        """Every page is used; nothing has to scroll; no file of the trainings changes."""
        try:
            runs = self.c_Runs(tmp_path)
            before, trial = self.c_Prints(runs), ViewerTrial()

            def Steps(script: DesktopScript) -> Iterator[Any]:
                """Pick a training and a neuron, change settings, take them back."""
                def Wait(done: Any) -> Iterator[Any]:
                    """Wait for the second thread."""
                    for _ in range(400):
                        if done():
                            return
                        yield
                    raise AssertionError("nothing was read")

                models, evaluation = trial.m_models, trial.m_evaluation
                assert models is not None and evaluation is not None
                ui = script.m_ui
                yield from Wait(lambda: "stage 2" in str(ui.get_value(models.m_title)).lower())
                for _ in range(4):  # the cards take their width
                    yield
                yield from script.m_mouse(script.m_point(models.m_sounds["whisper"].m_item, 0.2))
                yield from Wait(lambda: "Whisper" in str(ui.get_value(models.m_title)))
                rows = ui.get_item_children(models.m_list.m_table, 1)
                line = ui.get_item_children(rows[4], 1)[0]  # below the newest and a heading
                yield from script.m_mouse(script.m_point(line, 0.2))
                assert models.m_picked not in ("newest", "front")
                yield from Wait(lambda: "stage 1" in str(ui.get_value(models.m_title)).lower())
                assert models.m_network.m_select((0,))
                yield
                for area in (*trial.m_areas, *models.m_areas):
                    assert ui.get_y_scroll_max(area) == 0.0 == ui.get_x_scroll_max(area), area
                for name in models.m_sounds:
                    assert ui.get_item_rect_size(models.m_sounds[name].m_item)[0] > 150
                assert "neurons" in ui.get_value(models.m_facts)
                yield from script.m_mouse(script.m_point(trial.m_choice.m_buttons["Evaluation"]))
                yield
                yield from script.m_type(evaluation.m_goals["own"].m_item, "85")
                assert not evaluation.m_goal("own", "many"), "it is put back"
                assert ui.get_value(evaluation.m_goals["own"].m_item) == "85"
                yield from script.m_mouse(script.m_point(
                    evaluation.m_side.m_buttons[RatingPanel.REWARDS]))
                yield
                yield from script.m_mouse(script.m_point(evaluation.m_rewards.m_usual))
                stored = json.loads((tmp_path / TrialPractice.FOLDER / "studio.json").read_text())
                assert stored["schemes"]["whole"]["rewards"] == list(GoalRewards.USUAL)
                assert stored["random_start"] == 40.0, "the copy began with the real settings"
                yield from script.m_mouse(script.m_point(evaluation.m_back))
                assert evaluation.m_rewards.m_rewards == GoalRewards()
                yield from script.m_mouse(script.m_point(evaluation.m_again))
                assert evaluation.m_rewards.m_rewards.m_points == GoalRewards.USUAL
                assert evaluation.m_pick(StudioSettings.STAGE)
                assert evaluation.m_rewards.m_rewards == GoalRewards(), "the other rating has none"
                curve = evaluation.m_curve
                for way in (0.1, 0.2, 0.3, 0.4, 1.1, 1.2, 1.4, 1.6):  # as many as there can be
                    curve.m_add(way)
                assert len(curve.m_curve.m_points) == 14
                for _ in range(4):
                    yield
                for area in evaluation.m_areas:
                    assert ui.get_y_scroll_max(area) == 0.0 == ui.get_x_scroll_max(area), area
                assert trial.m_loop.m_card and trial.m_loop.m_card in trial.m_words()

            script = DesktopScript(trial.m_loop, Steps)
            assert trial.m_run(str(runs)) == 0 and script.m_check()
            assert self.c_Prints(runs) == before, "the trial only reads"
            assert (tmp_path / TrialPractice.FOLDER / ViewerTrial.CRASH).read_text() == ""
            assert "Error" not in trial.m_words()
        except Exception:
            raise
        finally:
            pass

    def test_the_copy_is_made_anew(self, tmp_path: Path) -> None:
        """What was tried the last time is gone; without real settings it is standard."""
        try:
            runs = tmp_path / "runs"
            real = StudioSettings(runs / SpecialistRound.FOLDER)
            real.m_set(StudioSettings.FAVOUR, 30.0)
            copy = TrialPractice.s_Begin(runs)
            copy.m_set(StudioSettings.FAVOUR, 10.0)
            assert TrialPractice.s_Begin(runs).m_get(StudioSettings.FAVOUR) == 30.0
            (real.m_root / StudioSettings.FILE).unlink()
            assert TrialPractice.s_Begin(runs).m_get(StudioSettings.FAVOUR) == 75.0
        except Exception:
            raise
        finally:
            pass

    def test_reads_without_trainings(self, tmp_path: Path) -> None:
        """An empty runs folder is no error."""
        try:
            news = TrialSource(tmp_path / "runs").m_read("speech", "gone")
            assert news.m_view is None and news.m_picked == "newest" and news.m_message
        except Exception:
            raise
        finally:
            pass

    def test_meter(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Pictures a second, and the slowest one for ten seconds."""
        try:
            now = [100.0]
            monkeypatch.setattr("time.perf_counter", lambda: now[0])
            meter = TrialMeter()
            assert not meter.m_add(80.0)
            for _ in range(50):
                now[0] += 0.02
                told = meter.m_add(5.0)
            now[0] += 0.02
            told = meter.m_add(5.0) or told
            assert told and meter.m_report()["pictures"] == pytest.approx(50.0, rel=0.05)
            assert meter.m_report()["slowest_ms"] == 80.0
            now[0] += 10.5
            meter.m_add(4.0)
            assert meter.m_report()["slowest_ms"] == 4.0 and meter.m_report()["memory_mb"] > 5.0
        except Exception:
            raise
        finally:
            pass
