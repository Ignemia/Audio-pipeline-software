"""What large networks cost, set by the user, arrives in the trainings and in the points."""

from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evaluation_change import EvaluationChange
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.size_rule import SizeRule
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating


class TestSizeRule:
    """One rule for single networks and one for the combined ones."""

    HARSH: SizeRule = SizeRule(8.0, 24.0, 20.0, 5.0, 64.0, 256.0, 15.0, 10.0)
    GOALS: StepGoals = StepGoals(m_own=80.0, m_others=50.0, m_noise=60.0)

    def test_costs(self) -> None:
        """Nothing in the free zone, the price at the limit, and a lot beyond it."""
        try:
            rule = self.HARSH
            assert rule.m_cost(8, 64) == 0.0 == rule.m_cost(None, None)
            assert rule.m_cost(None, 256) == pytest.approx(15.0)
            assert rule.m_cost(24, 256) == pytest.approx(35.0)
            assert rule.m_cost(24, None) == pytest.approx(20.0)
            assert rule.m_cost(26.4, None) == pytest.approx(25.0)
            assert rule.m_cost(None, 281.6) == pytest.approx(25.0), "10 % over: 10 % more"
            assert rule.m_cost(500, 9000) == pytest.approx(99.0), "never more than there is"
            assert SizeRule.s_FromDict(rule.m_to_dict(), rule) == rule
            for damaged in (None, {}, {"links_free": "x"}, {**rule.m_to_dict(), "links_cost": 99}):
                assert SizeRule.s_FromDict(damaged, rule) == rule
            with pytest.raises(ValueError, match="more than the limit"):
                SizeRule(30.0, 24.0, 20.0, 5.0, 64.0, 256.0, 15.0, 10.0)
        except Exception:
            raise
        finally:
            pass

    def test_unset_changes_nothing(self, tmp_path: Path) -> None:
        """Until the user sets it, no rule is another one than before."""
        try:
            special, _ = Rounds.c_Round(tmp_path)
            base = TrainingRating.s_Load(special.m_root.parent)
            assert StageRule.s_Whole(special.m_root).m_to_dict() == base.m_to_dict()
            made = SpecialistRule.s_Make(base)
            size = StageRule.s_Size(special.m_root, StudioSettings.SINGLE)
            assert size.m_neurons_cost == size.m_links_cost, "one number for both in earlier files"
            old = {name: value for name, value in base.m_to_dict().items() if "links_s" not in name}
            again = TrainingRating()
            assert again.m_from_dict({**old, "small_penalty": 0.2, "steep_penalty": 3.0})
            assert (again.m_links_small_penalty, again.m_links_steep_penalty) == (0.2, 3.0)
            assert size.m_apply(SpecialistRule.s_Make(base)).m_to_dict() == made.m_to_dict()
        except Exception:
            raise
        finally:
            pass

    def test_trainings_use_it(self, tmp_path: Path) -> None:
        """A changed size makes the trainings it concerns old, and only those."""
        try:
            special, _ = Rounds.c_Round(tmp_path)
            special.m_plan(TrainingProgram("mine").m_add({
                "speech": ProgramStep(M.NEAT, 1.0, m_goals=self.GOALS)}))
            settings, change = StudioSettings(special.m_root), EvaluationChange(special.m_root)
            folder = special.m_folder()
            assert folder is not None
            home = StepFolder.s_Of(folder, "speech", 1)
            small = StepFolder.s_Of(folder, TrainingProgram.COLUMNS[-1], 1)
            for step, rule in ((home, StageRule.s_Of(home)),
                               (small, StageRule.s_Whole(special.m_root))):
                step.m_path.mkdir(parents=True, exist_ok=True)
                rule.m_save(step.m_path)
            assert not change.m_is_old(home) and not change.m_is_old(small)
            settings.m_set(StudioSettings.SIZES, {StudioSettings.SINGLE: self.HARSH.m_to_dict()})
            assert change.m_is_old(home) and not change.m_is_old(small)
            assert StageRule.s_Of(home).m_size_cut(24, 256) == pytest.approx(0.35)
            settings.m_set(StudioSettings.SIZES, {StudioSettings.WHOLE: self.HARSH.m_to_dict()})
            assert change.m_is_old(small) and not change.m_is_old(home)
        except Exception:
            raise
        finally:
            pass

    def test_points_shown(self) -> None:
        """The points in a stage are those of the training; GRUs and combined ones pay nothing."""
        try:
            before = ShownSchemes.c_Stage, ShownSchemes.c_Whole, ShownSchemes.c_Size
            facts: dict[str, Any] = {"open_speech": 0.9, "open_others": 0.3, "open_noise": 0.2,
                                     "opening_error": 0.2, "neurons": 24, "links": 256}
            try:
                ShownSchemes.s_Use(before[0], before[1])
                free = self.GOALS.m_points(StepGoals.s_Values(facts))
                ShownSchemes.s_Use(before[0], before[1], self.HARSH)
                paid = self.GOALS.m_points(StepGoals.s_Values(facts))
                gru = self.GOALS.m_points(
                    StepGoals.s_Values({**facts, "neurons": None, "links": None}))
                rule = SpecialistRule.s_Make(TrainingRating(), goals=self.GOALS)
                assert free is not None and paid is not None
                assert paid[0] == pytest.approx(0.65 * free[0]) and gru == free
                assert self.HARSH.m_apply(rule).m_rate(facts) == pytest.approx(paid[0] / paid[1])
            finally:
                ShownSchemes.s_Use(*before)
        except Exception:
            raise
        finally:
            pass

    def test_in_the_window(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A typed number is stored for its kind of network; a wrong one says why not."""
        try:
            runs = Studio.c_Runs(tmp_path)
            root = runs / "specialists"

            def Visit(_: Any, page: Any) -> None:
                """Type into both columns."""
                panel = page.m_rating
                panel.m_pick("Size")
                size = panel.m_size
                single, whole = StudioSettings.SINGLE, StudioSettings.WHOLE
                assert size.m_type(single, "links_cost", "15 %") == ""
                assert size.m_type(whole, "links_most", "1024") == ""
                stored = StudioSettings(root).m_get(StudioSettings.SIZES)
                assert stored[single]["links_cost"] == 15.0
                assert stored[whole]["links_most"] == 1024.0
                assert ShownSchemes.c_Size is not None and ShownSchemes.c_Size.m_links_cost == 15.0
                assert "15.0 %" in size.m_words[single].cget("text")
                assert "not a number" in size.m_type(single, "links_beyond", "much")
                assert "from 0 to 50" in size.m_type(single, "neurons_cost", "70")
                assert "more than the limit" in size.m_type(single, "links_free", "7000")
                assert StudioSettings(root).m_get(StudioSettings.SIZES) == stored
                panel.m_pick("In its stage")
                assert not size.m_frame.winfo_manager() and panel.m_curve.m_frame.winfo_manager()

            before = ShownSchemes.c_Stage, ShownSchemes.c_Whole, ShownSchemes.c_Size
            try:
                assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
            finally:
                ShownSchemes.s_Use(*before)
        except Exception:
            raise
        finally:
            pass
