"""The points for the goals of a stage: what they are worth and that every method uses them."""

from pathlib import Path

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_population_evaluator import TestPopulationEvaluator as Problem
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.hybrid_breeder.utils import Hybrid_Gap
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure


class TestGoalPoints:
    """Closer to a goal is worth much, beyond it little."""

    GOALS: StepGoals = StepGoals(m_right=75.0, m_own=80.0, m_others=50.0, m_noise=60.0)

    def test_values_of_the_user(self) -> None:
        """Four values for a goal of 80 %, and the network that is close everywhere wins."""
        try:
            for value, points in ((50.0, 300), (70.0, 850), (80.0, 1000), (88.0, 1020)):
                assert GoalPoints.s_Points(value, 80.0) == pytest.approx(points, abs=1.0)
            line = GoalPoints.s_Points(np.linspace(0.0, 100.0, 401), 80.0)
            assert (np.diff(line) > 0.0).all() and line[-1] < 1050.0
            uneven = self.GOALS.m_points({"own": 88.0, "others": 53.0, "noise": 50.0})
            even = self.GOALS.m_points({"own": 79.0, "others": 50.0, "noise": 55.0})
            assert uneven is not None and even is not None and even[0] > uneven[0] + 50.0
            assert even[1] == 3000.0, "the share of right answers is not a goal of its own"
            assert GoalPoints.s_Words(2999.9, 3000.0) == "2,999 / 3,000", "never rounded up"
        except Exception:
            raise
        finally:
            pass

    def test_other_goals(self) -> None:
        """Only right, a size, and nothing asked."""
        try:
            assert StepGoals().m_points({"own": 50.0}) is None
            assert StepGoals(m_right=80.0).m_points({"right": 80.0}) == (1000.0, 1000.0)
            size = StepGoals(m_size=40.0)
            large, small = (size.m_points({"size": value}) for value in (60.0, 30.0))
            assert large is not None and small is not None and large[0] < 1000.0 < small[0]
            assert self.GOALS.m_points({}) == (0.0, 3000.0)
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

            assert Rate(0.79, 0.50, 0.55) > Rate(0.88, 0.53, 0.50)
            assert Rate(0.60, 0.60, 0.60) > max(Rate(0.0, 1.0, 1.0), Rate(1.0, 0.0, 0.0))
            only = SpecialistRule.s_Make(TrainingRating(), 0.7, 0.3, StepGoals(m_noise=60.0))
            assert not only.m_has_goals(), "always closed would be perfect"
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
