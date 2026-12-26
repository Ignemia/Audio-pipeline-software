"""The points for the goals of a stage: what they are worth and that every method uses them."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_population_evaluator import TestPopulationEvaluator as Problem
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.hybrid_breeder.utils import Hybrid_Gap
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure


class TestGoalPoints:
    """Closer to a goal is worth much, beyond it less."""

    GOALS: StepGoals = StepGoals(m_right=75.0, m_own=80.0, m_others=50.0, m_noise=60.0)

    def test_values_of_the_user(self) -> None:
        """The values for a goal of 80 %, and the network that is close everywhere wins."""
        try:
            for value, points in ((50.0, 300), (70.0, 850), (80.0, 1000), (86.0, 1050),
                                  (90.0, 1100), (96.0, 1150), (100.0, 1200)):
                assert GoalPoints.s_Points(value, 80.0) == pytest.approx(points, abs=1.0)
            line = GoalPoints.s_Points(np.linspace(0.0, 100.0, 401), 80.0)
            assert (np.diff(line) > 0.0).all() and GoalPoints.s_Points(100.0, 100.0) == 1200.0
            uneven = self.GOALS.m_points({"own": 88.0, "others": 53.0, "noise": 45.0})
            even = self.GOALS.m_points({"own": 79.0, "others": 50.0, "noise": 55.0})
            assert uneven is not None and even is not None and even[0] > uneven[0] + 50.0
            perfect = dict.fromkeys(("right", "own", "others", "noise"), 100.0)
            for goals in (self.GOALS, StepGoals(m_right=95.0, m_own=100.0, m_others=60.0)):
                assert goals.m_points(perfect) == pytest.approx((5000.0, 5000.0))
            reached = self.GOALS.m_points(self.GOALS.m_asked())
            assert reached is not None and reached[0] == pytest.approx(5000.0 / 1.2)
            assert sum(GoalPoints.STANDARD.values()) == GoalPoints.TOTAL
            assert GoalPoints.s_Words(2999.9, 3000.0) == "2,999 / 3,000", "never rounded up"
        except Exception:
            raise
        finally:
            pass

    def test_other_goals(self) -> None:
        """Only right, a size, and nothing asked."""
        try:
            assert StepGoals().m_points({"own": 50.0}) is None
            assert StepGoals(m_right=80.0).m_points({"right": 100.0}) == (5000.0, 5000.0)
            size = StepGoals(m_size=40.0)
            large, small = (size.m_points({"size": value}) for value in (60.0, 30.0))
            assert large is not None and small is not None
            assert large[0] < 5000.0 * GoalPoints.MET < small[0]
            assert self.GOALS.m_points({}) == (0.0, 5000.0)
        except Exception:
            raise
        finally:
            pass

    def test_rule(self) -> None:
        """The rating follows the points; the training error asks for noise as well."""
        try:
            rule = SpecialistRule.s_Make(TrainingRating(), 0.7, 0.3, self.GOALS)
            assert rule.m_has_goals() and not TrainingRating().m_has_goals()
            assert rule.m_shares() == pytest.approx((0.7 / 1.3, 0.3 / 1.3, 0.3 / 1.3))
            assert SpecialistRule.s_Make(TrainingRating(), 0.7, 0.3).m_shares()[2] < 1e-9
            teacher = TeacherRating()
            teacher.m_from_dict(rule.m_to_dict())

            def Rate(own: float, others: float, noise: float) -> float:
                """Return the rating for shares that are found or refused."""
                facts = {"open_speech": own, "open_others": 1.0 - others,
                         "open_noise": 1.0 - noise, "opening_error": 0.3}
                assert teacher.m_rate(facts) == rule.m_rate(facts), "a GRU counts the same"
                return rule.m_rate(facts)

            assert Rate(0.79, 0.50, 0.55) > Rate(0.88, 0.53, 0.45)
            assert Rate(0.60, 0.60, 0.60) > max(Rate(0.0, 1.0, 1.0), Rate(1.0, 0.0, 0.0))
            for own, others, noise in ((0.79, 0.50, 0.55), (0.88, 0.53, 0.50), (0.4, 0.9, 0.9)):
                share = 100.0 * rule.m_right(own, others, noise)
                shown = self.GOALS.m_points({"right": share, "own": 100.0 * own,
                                             "others": 100.0 * others, "noise": 100.0 * noise})
                assert shown is not None
                assert Rate(own, others, noise) == pytest.approx(shown[0] / shown[1])
            plain = SpecialistRule.s_Make(
                TrainingRating(), 0.7, 0.3, replace(self.GOALS, m_right=0.0))
            passed = (np.array([0.75, 0.85]), np.array([0.5, 0.5]), np.array([0.4, 0.4]))
            gains = [np.diff(one.m_goal_share(*passed))[0] for one in (rule, plain)]
            assert min(gains) > 0.0 and gains[0] != pytest.approx(gains[1]), "right is rewarded"
            only = SpecialistRule.s_Make(TrainingRating(), 0.7, 0.3, StepGoals(m_noise=60.0))
            assert not only.m_has_goals(), "always closed would be perfect"
        except Exception:
            raise
        finally:
            pass

    def test_the_split_can_be_set(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The page stores it, every page shows it and the next training is judged by it."""
        try:
            monkeypatch.setattr(GoalPoints, "c_Split", dict(GoalPoints.STANDARD))
            runs = Studio.c_Runs(tmp_path)
            only_own = {"own": 80.0, "right": 0.0, "others": 0.0, "noise": 0.0}

            def Visit(_: Any, page: Any) -> None:
                """Type three values and two that cannot be."""
                before = self.GOALS.m_points(only_own)
                assert page.m_points.m_set("own", "4000") and page.m_points.m_set("right", "0")
                assert not page.m_points.m_set("noise", "-1")
                assert not page.m_points.m_set("noise", "x")
                after = self.GOALS.m_points(only_own)
                assert before is not None and after is not None and after[0] > before[0]

            Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
            split = StudioSettings(runs / "specialists").m_points()
            assert split == {"own": 4000.0, "others": 1430.0, "noise": 1430.0, "right": 0.0}
            rule = SpecialistRule.s_Make(TrainingRating(), 0.7, 0.3, self.GOALS, split)
            shown = self.GOALS.m_points(only_own)
            assert shown is not None
            assert float(rule.m_goal_share(0.8, 1.0, 1.0)) == pytest.approx(shown[0] / 5000.0)
            stored = TrainingRating()
            assert stored.m_from_dict(rule.m_to_dict()) and stored.m_points_own == 4000.0
        except Exception:
            raise
        finally:
            pass

    def test_population_is_scored_by_points(self, tmp_path: Path) -> None:
        """The error of a whole generation is what its networks miss when measured singly."""
        try:
            torch = pytest.importorskip("torch")
            rule = SpecialistRule.s_Make(TrainingRating(), 0.7, 0.3, self.GOALS)
            genomes = Problem.c_Genomes(tmp_path, 4)
            dice = np.random.default_rng(3)
            sound = dice.normal(size=(6, K.BURN_IN_HOPS + 80, N.INPUT_COUNT)).astype(np.float32)
            labels = dice.choice([0, 1, -2, -3, -9], size=sound.shape[:2]).astype(np.int8)
            nothing = np.full((6, 10), np.nan)
            judge = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu", rule)
            assert judge.m_compile(genomes)
            errors = judge.m_evaluate(sound, labels, nothing)
            outputs = judge.m_outputs(sound)
            sizes = [Population_Size(genome) for genome in genomes]
            for error, answers, size in zip(errors, outputs, sizes, strict=True):
                facts = Rating_Measure(answers, labels, nothing, rule)
                missing = 1.0 - rule.m_quality(facts) + rule.m_size_cut(**size)
                assert missing <= error < missing + 0.05, "the smooth error only breaks ties"
            scenes = (None, torch.from_numpy(labels), torch.from_numpy(nothing))
            gaps = Hybrid_Gap(rule, sizes, torch.from_numpy(outputs), scenes, [9.0] * len(sizes))
            assert max(gaps) < 9.0
            assert Hybrid_Gap(TrainingRating(), sizes, None, scenes, [9.0]) == [9.0]
        except Exception:
            raise
        finally:
            pass
