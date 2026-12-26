"""Rewards for goals reached at the same time, and curves with any number of points."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.goal_rewards import GoalRewards
from tools.vad_training.point_scheme import PointScheme
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_rating import TrainingRating


class TestGoalRewards:
    """A network that reaches a goal more is worth more than one that only improves."""

    USUAL: GoalRewards = GoalRewards(GoalRewards.USUAL)
    GOALS: StepGoals = StepGoals(m_right=75.0, m_own=80.0, m_others=70.0, m_noise=60.0)

    def test_rewards(self) -> None:
        """The numbers of the user; all goals always bring the last one."""
        try:
            goals = [(80.0, 1.0), (70.0, 1.0), (60.0, 1.0), (75.0, 1.0)]
            for reached, points in enumerate((0.0, 700.0, 1500.0, 3000.0, 5000.0)):
                parts = [(goal - (place >= reached), goal, count)
                         for place, (goal, count) in enumerate(goals)]
                assert self.USUAL.m_given(parts) == points
            for asked, wanted in ((1, [5000]), (2, [1500, 5000]), (3, [700, 1500, 5000]),
                                  (6, [0, 700, 1500, 1500, 3000, 5000])):
                assert [self.USUAL.m_given([(float(place < reached), 1.0, 1.0)
                                            for place in range(asked)])
                        for reached in range(1, asked + 1)] == wanted
            assert self.USUAL.m_typed(0, 2000.0).m_points == (2000.0, 2000.0, 3000.0, 5000.0)
            assert self.USUAL.m_typed(3, 1000.0).m_points == (700.0, 1000.0, 1000.0, 1000.0)
            for wrong in ((1.0, 2.0), (3.0, 2.0, 4.0, 5.0), (0.0, 0.0, 0.0, 1e6),
                          (0.0, 0.0, 0.0, float("nan"))):
                assert GoalRewards.s_FromList(wrong) == GoalRewards()
                with pytest.raises(ValueError):
                    GoalRewards(wrong)
        except Exception:
            raise
        finally:
            pass

    def test_fitness(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Training and window agree; one goal more beats perfection in the goals there are."""
        try:
            scheme = PointScheme(m_rewards=self.USUAL)
            assert PointScheme.s_FromDict(json.loads(json.dumps(scheme.m_to_dict()))) == scheme
            assert PointScheme.s_FromDict({"split": {}}).m_rewards == GoalRewards(), "old files"
            for name in ("c_Stage", "c_Whole"):
                monkeypatch.setattr(ShownSchemes, name, scheme)
            monkeypatch.setattr(ShownSchemes, "c_Size", None)
            perfect = dict.fromkeys(("right", "own", "others", "noise"), 100.0)
            assert self.GOALS.m_points(perfect) == pytest.approx((10000.0, 10000.0))
            assert StepGoals.s_Whole(perfect) == pytest.approx(10000.0)
            assert self.GOALS.m_points(self.GOALS.m_asked()) == pytest.approx(
                (scheme.m_met(), 10000.0))
            plain, given = (SpecialistRule.s_Make(TrainingRating(), 0.6, 0.3, self.GOALS, one)
                            for one in (PointScheme(), scheme))
            again = TrainingRating()
            again.m_from_dict(json.loads(json.dumps(given.m_to_dict())))
            assert again.m_to_dict() == given.m_to_dict() != plain.m_to_dict()
            # one is perfect in its own sound and misses a goal, one just reaches all of them
            shares = (np.array([1.0, 0.80]), 1.0 - np.array([0.65, 0.70]),
                      1.0 - np.array([1.0, 0.60]))
            before, now = plain.m_goal_share(*shares), again.m_goal_share(*shares)
            assert before[0] > before[1] and now[1] > now[0]
            for place, rated in enumerate(now):
                own, others, noise = (float(part[place]) for part in shares)
                right = again.m_right(own, 1.0 - others, 1.0 - noise)
                shown = self.GOALS.m_points({
                    "own": 100.0 * own, "others": 100.0 * (1.0 - others),
                    "noise": 100.0 * (1.0 - noise), "right": 100.0 * right})
                assert shown is not None and rated == pytest.approx(shown[0] / shown[1])
        except Exception:
            raise
        finally:
            pass

    def test_more_points(self) -> None:
        """A new point changes nothing until it is moved; the fixed ones cannot be removed."""
        try:
            curve = GoalCurve()
            more, place = curve.m_added(0.75)
            assert place == 2 and more.m_points[2] == (0.75, 57.5)
            assert more.m_share(60.0, 80.0) == pytest.approx(curve.m_share(60.0, 80.0))
            assert more.m_without(2) == curve and GoalCurve.s_FromList(more.m_to_list()) == more
            assert more.m_moved(2, 0.7, 80.0).m_points[2] == (0.7, 80.0)
            for way in (0.0, 0.626, 1.0, 1.01, 2.0, 2.5):
                with pytest.raises(ValueError):
                    curve.m_added(way)
            for place in (0, 3, 7):
                with pytest.raises(ValueError):
                    curve.m_without(place)
            for beyond in (False, True):
                for _ in range(GoalCurve.SIDE - (4 if beyond else 2)):
                    curve = curve.m_added(curve.m_widest(beyond))[0]
                with pytest.raises(ValueError):
                    curve.m_added(curve.m_widest(beyond))
            bare = curve
            while any(map(bare.m_can_go, range(len(bare.m_points)))):
                bare = bare.m_without(next(filter(bare.m_can_go, range(len(bare.m_points)))))
            assert bare.m_points == ((0.0, 0.0), (1.0, 100.0), (2.0, 120.0))
        except Exception:
            raise
        finally:
            pass

    def test_set_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """With the mouse and with numbers; every change is stored for its rating only."""
        try:
            for name in ("c_Stage", "c_Whole"):
                monkeypatch.setattr(ShownSchemes, name, PointScheme())
            runs = Studio.c_Runs(tmp_path)

            def Visit(_: Any, page: Any) -> None:
                """Change curve and rewards of the stage."""
                panel = page.m_rating
                assert panel.m_pick("In its stage")
                editor = panel.m_curve
                table, count = editor.m_table, len(editor.m_curve.m_points)
                spot = editor.m_place(0.3, editor.m_curve.m_worth(0.3))
                assert editor.m_press(*spot) and editor.m_drag(*editor.m_place(0.3, 25.0))
                assert editor.m_release() and editor.m_curve.m_points[1] == (0.3, 25.0)
                assert table.m_fields[1, 0].get() == "30" and table.m_fields[1, 1].get() == "25"
                assert table.m_set(1, 1, "20") and editor.m_curve.m_points[1] == (0.3, 20.0)
                assert not editor.m_press_right(*editor.m_place(0.45, 90.0)), "nothing there"
                assert editor.m_press_right(*editor.m_place(0.3, 20.0))
                assert editor.m_add(1.9) and not editor.m_add(1.9) and not editor.m_remove(0)
                assert len(editor.m_curve.m_points) == count + 1
                assert (count, 1) in table.m_fields and editor.m_table.m_set(count - 1, 1, "18")
                assert panel.m_turn(panel.REWARDS)
                assert not panel.m_split.m_frame.winfo_manager()
                sheet = panel.m_rewards
                assert sheet.m_take(self.USUAL) and "10,000" in sheet.m_words.cget("text")
                assert sheet.m_type(1, 3225.0)
                assert [slider.m_shown() for slider in sheet.m_sliders] == [
                    "700", "3225", "3225", "5000"]
                assert panel.m_pick("Whole network")
                assert sheet.m_rewards == GoalRewards(), "each rating has its own"
                assert panel.m_pick("Size") and panel.m_pick("In its stage")
                assert sheet.m_frame.winfo_manager() and not panel.m_split.m_frame.winfo_manager()

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
            settings = StudioSettings(runs / "specialists")
            stage = settings.m_scheme("stage")
            assert stage.m_rewards.m_points == (700.0, 3225.0, 3225.0, 5000.0)
            assert stage.m_curve.m_points[7] == (1.9, 118.0)
            assert settings.m_scheme("gru") == stage
            assert settings.m_scheme("whole") == PointScheme()
        except Exception:
            raise
        finally:
            pass
