"""Early generations breed by quality at cost, later ones by the whole rule."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tools.vad_training.chance_breeder import ChanceBreeder
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.example_networks import ExampleNetworks
from tools.vad_training.first_population import FirstPopulation
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.population_design import PopulationDesign
from tools.vad_training.population_history import PopulationHistory
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.quality_at_cost import QualityAtCost as Qac
from tools.vad_training.rule_extras import RuleExtras
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class TestQualityAtCost:
    """The example is the user's: 5000 points at 250, and 2500 at 50."""

    GOALS: StepGoals = StepGoals(m_own=80.0, m_others=50.0, m_noise=60.0)

    def test_powers(self) -> None:
        """They move evenly from the first to the last generation and then end."""
        try:
            assert Qac.s_Value(5000.0, 250.0) == 20.0 and Qac.s_Value(2500.0, 50.0) == 50.0
            assert Qac.s_Value(10.0, 0.1) == 10.0 and Qac.s_Value(None, 1.0) is None
            plan = TrainingSettings("neat")
            powers = [Qac.s_Powers(generation, plan) for generation in range(9)]
            assert powers[0] == pytest.approx((1.2, 0.8))
            assert powers[7] == pytest.approx((1.0, 1.4)) and powers[8] is None
            middle = [Qac.s_Powers(generation, plan) or (0.0, 0.0) for generation in (3, 4)]
            assert np.mean(middle, axis=0) == pytest.approx((1.1, 1.1))
            plan.m_change({"qac_last": 1})
            assert Qac.s_Powers(0, plan) == pytest.approx((1.2, 0.8))
            plan.m_change({"qac_last": 0})
            assert Qac.s_Powers(0, plan) is None
        except Exception:
            raise
        finally:
            pass

    def test_marks(self) -> None:
        """What a network breeds by; the small one gets ahead as the powers move."""
        try:
            rule = SpecialistRule.s_Make(TrainingRating(), goals=self.GOALS)
            rule.m_extras = RuleExtras(NeuronPrice())
            members: list[Any] = [ExampleNetworks.s_Wired(4, 40, 1, 0.0),
                                  ExampleNetworks.s_Wired(4, 8, 1, 0.0)]
            prices = [NeuronPrice().m_price(NeuronPrice.s_Wiring(one)) or 0.0 for one in members]
            errors = np.array([0.0, 0.5])
            for powers in ((1.2, 0.8), (1.0, 1.4)):
                assert Qac.s_Mark(members, errors, rule, powers)
                worth = [getattr(one, ChanceBreeder.WORTH) for one in members]
                wanted = [score ** powers[0] / max(1.0, price) ** powers[1]
                          for score, price in zip((1.0, 0.5), prices, strict=True)]
                assert worth[0] / worth[1] == pytest.approx(wanted[0] / wanted[1])
                assert max(worth) == 1.0
            for member, fitness in zip(members, (-9.0, -0.5), strict=True):
                member.fitness = fitness
            marked = np.diff(ChanceBreeder.s_Edges(members, 4.0, True), prepend=0.0)
            assert marked[0] > 0.0
            assert not Qac.s_Mark(members, errors, rule, None)
            assert not hasattr(members[0], ChanceBreeder.WORTH)
            plain = np.diff(ChanceBreeder.s_Edges(members, 4.0, True), prepend=0.0)
            assert plain[0] < marked[0], "by the whole rule the large one has next to no chance"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("last", "cost", "comes"), [
        (50, 0.0, True), (50, 3.0, False), (0, 0.0, False)])
    def test_in_a_real_training(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, last: int, cost: float, comes: bool
    ) -> None:
        """Half of the first networks are large. Their children depend on the power of the cost,
        and without quality at cost they have none.
        """
        try:
            pytest.importorskip("neat")
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            plan = TrainingSettings.s_Load(special.m_root.parent, "neat")
            plan.m_change({"qac_last": last, "qac_cost": cost, "qac_cost_end": cost,
                           "grow_after": 0, "elites": 1})
            plan.m_save(special.m_root.parent)
            settings = StudioSettings(special.m_root)
            first = FirstPopulation(3, 3, 9, 9, (PopulationDesign((5,), 240, 50.0),))
            settings.m_set(StudioSettings.FIRST, first.m_to_dict())
            settings.m_set(StudioSettings.PRICE, NeuronPrice(
                m_inputs_free=8.0, m_inputs_more=16.0, m_more=6.0, m_growth=25.0).m_to_dict())
            settings.m_set(StudioSettings.NORMAL, False)
            goals = StepGoals(m_right=99.0, m_own=99.0, m_others=99.0, m_noise=99.0)
            step = ProgramStep(M.NEAT, 0.1, goals)
            home = StepFolder.s_Of(special.m_plan(
                TrainingProgram("real").m_add({"singing": step})), "singing", 1)
            home.m_order(step)
            assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
            history = PopulationHistory(home.m_path)
            history.m_update()
            rows = history.m_rows
            later = rows["links"][rows["generation"] == 1]
            large = later[later > 60]
            assert (len(large) > 5) if comes else (len(large) <= 2), sorted(later.tolist())
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()
