"""Large networks breed by what they can do before their size counts."""

import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.example_networks import ExampleNetworks
from tools.vad_training.first_population import FirstPopulation
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.open_start import OpenStart
from tools.vad_training.population_design import PopulationDesign
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.population_history import PopulationHistory
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.rule_extras import RuleExtras
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class TestOpenStart:
    """The price is so harsh that a large network could never win with it."""

    HARSH: NeuronPrice = NeuronPrice(
        m_inputs_free=8.0, m_inputs_more=16.0, m_more=6.0, m_growth=25.0)

    def test_how_much_a_size_may_cost(self) -> None:
        """Nothing first, then more with every generation, then whatever the rule says."""
        try:
            told = [OpenStart.s_Most(generation, 4) for generation in range(9)]
            assert told == [0.0] * 4 + [0.25, 0.5, 0.75, 1.0, math.inf]
            assert OpenStart.s_Most(0, 0) == math.inf, "turned off"
        except Exception:
            raise
        finally:
            pass

    def test_scores_and_the_judged(self) -> None:
        """A good large network leads while it is free; the best small one is judged as well."""
        try:
            rule = SpecialistRule.s_Make(TrainingRating(), goals=StepGoals(
                m_own=80.0, m_others=50.0, m_noise=60.0))
            rule.m_extras = RuleExtras(self.HARSH)
            facts = {"open_speech": 0.9, "open_others": 0.3, "open_noise": 0.2,
                     "opening_error": 0.2, "neurons": 5, "links": 240, "wiring": [48, 1, 0, 0] * 5}
            scores = [OpenStart.s_Score(rule, facts, most) for most in (0.0, 0.5, math.inf)]
            assert scores[0] == pytest.approx(rule.m_quality(facts))
            assert scores[1] == pytest.approx(0.5 * scores[0])
            assert scores[2] == rule.m_rate(facts) == pytest.approx(0.01 * scores[0])
            members: list[Any] = [ExampleNetworks.s_Wired(4, 48 if place < 20 else 4, 1, 0.0)
                                  for place in range(24)]
            for place, member in enumerate(members):
                member.key = place
            losses = np.linspace(0.1, 0.5, 24)
            free = OpenStart.s_Judged(losses, members, [15], rule, 0.0)
            assert free[:9] == [*range(8), 15] and set(range(20, 24)) <= set(free)
            assert OpenStart.s_Judged(losses, members, [], rule, math.inf) == list(range(8))
            assert Population_Size(members[0])["neurons"] == 4 and N.OPEN == 0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("free", [0, 50])
    def test_in_a_real_training(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, free: int
    ) -> None:
        """Half of the first networks are large: they have children only when size is free."""
        try:
            pytest.importorskip("neat")
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            plan = TrainingSettings.s_Load(special.m_root.parent, "neat")
            plan.m_change({"size_after": free, "grow_after": 0, "elites": 1})
            plan.m_save(special.m_root.parent)
            settings = StudioSettings(special.m_root)
            first = FirstPopulation(3, 3, 9, 9, (PopulationDesign((5,), 240, 50.0),))
            settings.m_set(StudioSettings.FIRST, first.m_to_dict())
            settings.m_set(StudioSettings.PRICE, self.HARSH.m_to_dict())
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
            assert (len(large) > 5) if free else (len(large) <= 2), sorted(later.tolist())
            assert not free or large.min() < 200, "children of both are half way in size"
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()
