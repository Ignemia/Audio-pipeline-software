"""The ratings that can be set: curve, whole network and stage, GRUs, and combined networks."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.point_scheme import PointScheme
from tools.vad_training.program_progress import ProgramProgress
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating


class TestRatingPanel:
    """What is set in the window arrives where networks are judged."""

    GOALS: StepGoals = StepGoals(m_right=75.0, m_own=80.0, m_others=50.0, m_noise=60.0)
    VALUES: dict[str, float | None] = {"own": 85.0, "right": 75.0, "others": 60.0, "noise": 60.0}
    TOGETHER: dict[str, Any] = {
        "opening_error": 0.1, "open_speech": 0.95, "open_whisper": 0.9, "open_singing": 0.85,
        "open_noise": 0.2, "kinds": [0.9, 0.7, 0.8],
    }

    def test_curve(self) -> None:
        """Points stay in order, the goal stays put, and a damaged curve becomes the standard."""
        try:
            curve = GoalCurve()
            moved = curve.m_moved(5, 1.9, 140.0)
            assert moved.m_points[5] == (1.78, 115.0), "its neighbours hold it"
            assert curve.m_moved(3, 0.5, 10.0) == curve == curve.m_moved(0, 0.5, 10.0)
            steep = curve.m_moved(7, 0.3, 400.0)
            assert steep.m_points[7] == (2.0, 150.0) and steep.m_met() == pytest.approx(1 / 1.5)
            assert GoalCurve.s_FromList(steep.m_to_list()) == steep
            flat = curve
            for place in (4, 5, 6, 7):
                flat = flat.m_moved(place, flat.m_points[place][0], 0.0)
            assert flat.m_met() == 1.0 and flat.m_share(100.0, 80.0) == flat.m_share(80.0, 80.0)
            for wrong in (None, [], [[0, 0], [2, 120]], [[0, 0], [1, 100], [0.5, 3], [2, 120]]):
                assert GoalCurve.s_FromList(wrong) == curve
            for goal in (50.0, 80.0, 100.0):
                assert curve.m_share(np.array([0.0, 100.0]), goal).tolist() == [0.0, 1.0]
        except Exception:
            raise
        finally:
            pass

    def test_typed_points(self) -> None:
        """A typed value is exact; points in its way are pushed, but never across the goal."""
        try:
            curve = GoalCurve()
            made = curve.m_typed(4, 1.6, 118.0)
            assert made.m_points[4:] == ((1.6, 118.0), (1.62, 118.0), (1.8, 118.0), (2.0, 120.0))
            back = made.m_typed(6, 1.1, 101.0)
            assert back.m_points[3:] == (
                (1.0, 100.0), (1.06, 101.0), (1.08, 101.0), (1.1, 101.0), (2.0, 120.0))
            assert curve.m_typed(1, 0.9, 90.0).m_points[:4] == (
                (0.0, 0.0), (0.9, 90.0), (0.92, 90.0), (1.0, 100.0))
            assert curve.m_typed(7, 1.2, 100.0).m_points[4:] == (
                (1.3, 100.0), (1.5, 100.0), (1.8, 100.0), (2.0, 100.0)), "nothing on top"
            for place, way, worth in ((4, 1.3, 99.0), (4, 0.9, 105.0), (7, 2.0, 151.0),
                                      (2, 0.99, 85.0), (3, 1.1, 100.0), (4, float("nan"), 105.0)):
                with pytest.raises(ValueError):
                    curve.m_typed(place, way, worth)
        except Exception:
            raise
        finally:
            pass

    def test_whole_network(self) -> None:
        """The same in every stage; a combined network shares the points among its voices."""
        try:
            perfect = dict.fromkeys(("own", "others", "noise", "right"), 100.0)
            assert StepGoals.s_Whole(perfect) == pytest.approx(5000.0)
            assert StepGoals.s_Whole({**perfect, "noise": None}) == pytest.approx(5000.0)
            assert StepGoals.s_Whole(StepGoals.s_Values({})) is None
            values = StepGoals.s_Values(self.TOGETHER, 0.8)
            assert (values["kinds"], values["whisper"], values["noise"]) == (70.0, 90.0, 80.0)
            some = StepGoals.s_Whole(values)
            better = StepGoals.s_Whole({**values, "kinds": 90.0})
            assert some is not None and better is not None and 0.0 < some < better < 5000.0
        except Exception:
            raise
        finally:
            pass

    def test_goals_of_combined_networks(self, tmp_path: Path) -> None:
        """Each of them can hold the stage open, also in rounds that only stored their status."""
        try:
            for goal, met in ((StepGoals(m_kinds=70.0, m_whisper=90.0), True),
                              (StepGoals(m_singing=90.0), False), (StepGoals(m_noise=85.0), False),
                              (StepGoals(m_rating=80.0, m_right=90.0), True)):
                program = TrainingProgram("whole").m_add(
                    {"speech": ProgramStep(M.NEAT), "joined": ProgramStep(M.JOIN, m_goals=goal)})
                folder = tmp_path / f"{met}{goal.m_words({})}"
                home = StepFolder.s_Of(folder, "joined", 1)
                home.m_order(program.m_rows[0]["joined"])
                home.m_finish(rating=0.8, facts=self.TOGETHER)
                progress = ProgramProgress(folder, program)
                assert goal.m_is_met(progress.m_values(1, "joined")) == met, goal
            for column in ("joined", "small"):
                assert {"rating", "speech", "whisper", "singing", "noise", "kinds"} <= set(
                    StepGoals.s_Names(column))
        except Exception:
            raise
        finally:
            pass

    def test_noise_of_a_gru(self) -> None:
        """A higher limit lets a louder GRU live; its cost is a part of the rating."""
        try:
            facts = {**self.TOGETHER, "open_noise": 0.45}
            strict, mild = TeacherRating(), TeacherRating()
            assert mild.m_from_dict({"gru_noise_most": 0.6, "gru_noise_cost": 0.0})
            assert strict.m_is_loud(facts) and not mild.m_is_loud(facts)
            assert strict.m_rate(facts) < mild.m_rate(facts)
            assert "below 40%" in strict.m_problems(facts)[1]
        except Exception:
            raise
        finally:
            pass

    def test_set_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Three ratings that do not disturb each other; GRUs follow the stage until changed."""
        try:
            for name in ("c_Stage", "c_Whole"):
                monkeypatch.setattr(ShownSchemes, name, PointScheme())
            runs = Studio.c_Runs(tmp_path)
            root = runs / "specialists"
            old = {"own": 2000.0, "others": 1000.0, "noise": 1000.0, "right": 1000.0}
            StudioSettings(root).m_set(StudioSettings.POINTS, old)

            def Drag(editor: Any, place: int, way: float, worth: float) -> bool:
                """Drag a point of the curve with the mouse."""
                assert editor.m_press(*editor.m_place(*editor.m_curve.m_points[place]))
                assert editor.m_drag(*editor.m_place(way, worth))
                return editor.m_release()

            def Visit(_: Any, page: Any) -> None:
                """Change each of them."""
                panel = page.m_rating
                whole, stage = StepGoals.s_Whole(self.VALUES), self.GOALS.m_points(self.VALUES)
                assert panel.m_numbers.m_set("own", "70") and not panel.m_numbers.m_set("own", "0")
                assert StepGoals.s_Whole(self.VALUES) != whole
                assert self.GOALS.m_points(self.VALUES) == stage
                assert panel.m_pick("In its stage") and panel.m_split.m_values == old, "kept"
                assert not panel.m_curve.m_press(0.0, 0.0) and not panel.m_curve.m_release()
                assert Drag(panel.m_curve, 7, 2.0, 140.0)
                assert self.GOALS.m_points(self.VALUES) != stage
                table = panel.m_curve.m_table
                assert table.m_fields[7, 1].get() == "40", "dragging fills the field"
                assert table.m_set(4, 0, "40 %") and table.m_set(4, 1, "7,5")
                assert panel.m_curve.m_curve.m_points[4] == (1.4, 107.5)
                assert StudioSettings(root).m_scheme("stage").m_curve == panel.m_curve.m_curve
                for wrong in ("", "abc", "99", "-1"):
                    assert not table.m_set(4, 0, wrong) and table.m_fields[4, 0].get() == "40"
                assert table.m_set(1, 0, "50") and table.m_fields[1, 0].get() == "50"
                assert panel.m_pick("GRU in its stage") and not panel.m_like.winfo_manager()
                assert panel.m_curve.m_curve.m_points[7] == (2.0, 140.0), "like the stage"
                assert panel.m_split.m_slide("own", 3000.0) and panel.m_split.m_release()
                assert panel.m_like.winfo_manager()
                assert panel.m_numbers.m_set("gru_noise_most", "50")
                assert not panel.m_numbers.m_set("gru_noise_most", "1")
                assert page.m_priority.m_slide("speech", 40.0) and page.m_priority.m_release()

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
            settings = StudioSettings(root)
            stage, gru = (settings.m_scheme(name) for name in ("stage", "gru"))
            assert stage.m_split == old and gru.m_split["own"] == 3000.0
            assert settings.m_scheme("whole").m_goals["own"] == 70.0
            assert settings.m_teacher()["gru_noise_most"] == 0.5
            shares = json.loads((root / "priorities.json").read_text(encoding="utf-8"))
            assert shares["speech"] == 40.0 and sum(shares.values()) == 100.0
            rule = SpecialistRule.s_Make(TrainingRating(), 0.7, 0.3, self.GOALS, stage)
            again = TrainingRating()
            assert again.m_from_dict(json.loads(json.dumps(rule.m_to_dict())))
            assert again.m_points_curve == stage.m_curve and again.m_points_own == 2000.0
            assert settings.m_set_scheme("gru", None) and settings.m_scheme("gru") == stage
        except Exception:
            raise
        finally:
            pass

    def test_every_method_gets_its_rule(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A GRU is trained by its own scheme, its small copy and all others by the stage's."""
        try:
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            split = {"own": 3500.0, "others": 500.0, "noise": 500.0, "right": 500.0}
            StudioSettings(special.m_root).m_set_scheme("gru", PointScheme(split))
            program = TrainingProgram("mine").m_add({"singing": ProgramStep(M.GRU, 0.2)})
            home = StepFolder.s_Of(special.m_plan(program), "singing", 1)
            home.m_order(program.m_rows[0]["singing"])
            assert type(special).s_Work(home.m_path, tmp_path) == 0
            copies = list(home.m_path.glob("*/rating.json"))
            assert TrainingRating.s_Load(home.m_path).m_points_own == 3500.0 and copies
            assert {TrainingRating.s_Load(path.parent).m_points_own for path in copies} == {1430.0}
        except Exception:
            raise
        finally:
            from tools.vad_training.network_shape import NetworkShape

            NetworkShape.s_Use()
