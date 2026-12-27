"""Size limits, the metric that comes first, and what happens after all goals are reached."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.goal_watch import GoalWatch
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.program_progress import ProgramProgress
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.round_time import RoundTime
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_program import TrainingProgram


class TestGoalWatch:
    """What is due is only written down; one test really trains, for seconds."""

    GOALS: StepGoals = StepGoals(m_right=75.0, m_own=70.0, m_others=60.0, m_noise=60.0)
    STEP: ProgramStep = ProgramStep(M.NEAT, 20.0, GOALS)

    @staticmethod
    def c_Facts(right: float, neurons: int = 10, links: int = 100) -> dict[str, Any]:
        """Return what is known about a network that is right in so many percent."""
        try:
            return {"opening_error": 1.0 - right / 100.0, "open_speech": right / 100.0,
                    "open_others": 0.2, "open_noise": 0.2, "neurons": neurons, "links": links,
                    "wiring": [links // neurons, 1, 0, 0] * neurons}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Home(root: Path, step: ProgramStep) -> StepFolder:
        """Order a training of speech."""
        try:
            program = TrainingProgram("one").m_add({"speech": step})
            StepFolder.s_Store(root / "round1" / StepFolder.PROGRAM, program.m_to_dict())
            home = StepFolder.s_Of(root / "round1", "speech", 1)
            home.m_order(step)
            return home
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("least", "more", "both", "hit", "ends"), [
        (0.0, 0, False, 3, 3),  # at once
        (10.0, 0, False, 3, 10),  # the least time
        (0.0, 4, False, 3, 7),  # some generations more
        (10.0, 4, False, 3, 7), (10.0, 4, True, 3, 10),  # the first of them, or both
        (10.0, 4, False, 8, 10), (10.0, 4, True, 8, 12),
        (10.0, 4, False, 12, 16),  # the least time is long over
    ])
    def test_when_it_ends(
        self, tmp_path: Path, least: float, more: int, both: bool, hit: int, ends: int
    ) -> None:
        """A generation takes a minute; hit is the one that reaches the goals."""
        try:
            step = replace(self.STEP, m_least=least, m_more=more, m_both=both)
            home = self.c_Home(tmp_path, step)
            assert TrainingProgram.s_FromDict(StepFolder.s_Json(
                home.m_round / StepFolder.PROGRAM) or {}).m_rows[0]["speech"] == step
            for generation in range(1, 30):
                watch = GoalWatch(home)  # a new one each time: it may have been stopped
                facts = self.c_Facts(80.0 if generation >= hit else 60.0)
                over = watch.m_look(facts, generation, 60.0 * generation)
                assert watch.m_holds() == (hit <= generation and not over)
                assert bool(GoalWatch.s_Note(home.m_path)) == (generation >= hit)
                if over:
                    break
            assert generation == ends
        except Exception:
            raise
        finally:
            pass

    def test_time_left(self, tmp_path: Path) -> None:
        """The card counts what is left after the goals, not the time of the round."""
        try:
            step = replace(self.STEP, m_more=6)
            home = self.c_Home(tmp_path, step)
            GoalWatch(home).m_look(self.c_Facts(80.0), 10, 600.0)
            row = {"step": step, "home": home, "state": "running", "rest": 9999.0,
                   "reached": GoalWatch.s_Note(home.m_path),
                   "status": {"generation": 12, "trained_seconds": 720.0}}
            left = RoundTime.s_Left(row)
            assert left == pytest.approx(240.0)
            assert "goes on for about 4 min" in RoundTime.s_Words(left, True, True)
            assert RoundTime.LONGER in RoundTime.s_Words(left, True)
            assert GoalWatch(home).m_look(self.c_Facts(70.0), 13, 780.0) is False
            assert not GoalWatch.s_Note(home.m_path), "the goals were made higher"
            assert GoalWatch(home, sized=False).m_look(
                {**self.c_Facts(80.0), "neurons": None}, 20, 900.0) is False
        except Exception:
            raise
        finally:
            pass

    def test_trains_again_only_for_that(self, tmp_path: Path) -> None:
        """A stage whose goals are reached before it begins is skipped, or trains its round."""
        try:
            root = tmp_path / "round1"
            EvolutionRunFolder(root / "speech").m_write_status(facts=self.c_Facts(80.0))
            for step, due in ((self.STEP, 0), (replace(self.STEP, m_more=5), 1),
                              (replace(self.STEP, m_least=5.0), 1)):
                made = TrainingProgram("one").m_add({"speech": step})
                assert len(ProgramProgress(root, made).m_due()) == due
            home = StepFolder.s_Of(root, "speech", 1)
            home.m_order(step)
            home.m_finish(better=True)
            assert ProgramProgress(root, made).m_is_complete(), "one round, no other after it"
        except Exception:
            raise
        finally:
            pass

    def test_limits(self, tmp_path: Path) -> None:
        """A large network is never accepted, whatever it reaches, and never beats a small one."""
        try:
            goals = replace(self.GOALS, m_neurons=20.0, m_links=300.0)
            home = self.c_Home(tmp_path, replace(self.STEP, m_goals=goals))
            large, small = self.c_Facts(95.0, 21, 200), self.c_Facts(76.0, 20, 300)
            assert set(goals.m_missing(StepGoals.s_Values(large))) == {"neurons"}
            assert goals.m_words(StepGoals.s_Values(large)) == "neurons 21 of at most 20"
            assert goals.m_is_met(StepGoals.s_Values(small))
            rule, poor = StageRule.s_Of(home), self.c_Facts(60.0, 5, 50)
            assert rule.m_worth(small) > 1.0 > rule.m_worth(large) > 0.0
            assert rule.m_worth(poor) < 1.0, "small is not enough"
            costs = [rule.m_size_cut(neurons, 200) for neurons in (20, 21, 30, 40)]
            assert costs == sorted(costs) and costs[1] - costs[0] > 0.1
            assert GoalWatch(home).m_look(large, 1, 60.0) is False
            assert GoalWatch(home).m_look(small, 2, 120.0) is True
            priced = replace(self.GOALS, m_price=2.0)
            assert set(priced.m_missing(StepGoals.s_Values(self.c_Facts(80.0, 40, 40)))) == {
                "price"}
            with pytest.raises(ValueError, match="joined has no links, neurons"):
                TrainingProgram("x").m_add({"joined": ProgramStep(M.JOIN, 1.0, goals)})
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("metric", ["own", "others", "noise", "right", "score"])
    def test_first_metric(self, tmp_path: Path, metric: str) -> None:
        """What comes first weighs more than before; in the other direction less is better."""
        try:
            name = {"own": "open_speech", "others": "open_others", "noise": "open_noise"}.get(
                metric, "open_speech")
            worse = self.c_Facts(80.0)
            step = 0.1 if name == "open_speech" else -0.1
            better = {**worse, name: worse[name] + step}

            def Gain(goals: StepGoals) -> float:
                """Return what the better one has more, by the rule and as shown points."""
                rule = StageRule.s_Of(self.c_Home(
                    tmp_path / f"{goals.m_priority}{goals.m_lower}", ProgramStep(
                        M.NEAT, 1.0, goals)))
                for facts in (worse, better):
                    right = rule.m_right(facts["open_speech"], 1.0 - facts["open_others"],
                                         1.0 - facts["open_noise"])
                    facts["opening_error"] = 1.0 - right
                    shown = goals.m_points(StepGoals.s_Values({**facts, "wiring": None}))
                    assert shown is not None
                    rated = rule.m_rate({**facts, "neurons": None, "links": None, "wiring": None})
                    assert shown[0] / shown[1] == pytest.approx(rated, abs=2e-3)
                return rule.m_quality(better) - rule.m_quality(worse)

            usual = Gain(self.GOALS)
            first = Gain(replace(self.GOALS, m_priority=metric, m_weight=100.0))
            turned = Gain(replace(self.GOALS, m_priority=metric, m_weight=100.0, m_lower=True))
            assert turned < usual / 2.0 < first
            assert first + turned == pytest.approx(usual, abs=1e-6)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("metric", ["neurons", "links", "price"])
    def test_first_size(self, tmp_path: Path, metric: str) -> None:
        """A smaller network gains, or a larger one when that is wanted."""
        try:
            goals = replace(self.GOALS, m_priority=metric, m_lower=True, m_weight=50.0)
            small, large = self.c_Facts(80.0, 5, 50), self.c_Facts(80.0, 9, 90)
            lower = StageRule.s_Of(self.c_Home(tmp_path / "a", ProgramStep(M.NEAT, 1.0, goals)))
            higher = StageRule.s_Of(self.c_Home(tmp_path / "b", ProgramStep(
                M.NEAT, 1.0, replace(goals, m_lower=False))))
            usual = StageRule.s_Of(self.c_Home(tmp_path / "c", ProgramStep(
                M.NEAT, 1.0, self.GOALS)))
            ahead = [rule.m_size_cut(9, 90, large["wiring"]) - rule.m_size_cut(
                5, 50, small["wiring"]) for rule in (higher, usual, lower)]
            assert ahead == sorted(ahead) and len(set(ahead)) == 3, "what a small one gains"
            assert lower.m_rate(small) > lower.m_rate(large)
            assert StepGoals.s_FromDict(goals.m_to_dict()) == goals
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("method", [M.NEAT, M.HYBRID])
    def test_really_trains_on(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: M
    ) -> None:
        """Goals that everything reaches: it trains three generations more, then ends."""
        try:
            pytest.importorskip("neat")
            pytest.importorskip("torch")
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            step = ProgramStep(method, 5.0, StepGoals(m_right=1.0), m_more=3)
            home = StepFolder.s_Of(special.m_plan(
                TrainingProgram("real").m_add({"singing": step})), "singing", 1)
            home.m_order(step)
            assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
            status, note = EvolutionRunFolder(home.m_path).m_read_status(), GoalWatch.s_Note(
                home.m_path)
            assert status["state"] == "finished" and home.m_done() is not None
            assert status["generation"] == note["generation"] + 3
            assert status["trained_seconds"] < 60.0, "not the five minutes of the round"
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """The second tab of a step has all of it; its goals can be given to all sounds."""
        try:
            runs = Studio.c_Runs(tmp_path)

            def Visit(_: Any, page: Any) -> None:
                """Type into the step of a stage that has not begun."""
                editor = Studio.c_Part(page, "editor")
                assert page.m_pick(2, "speech") and editor.m_show_tab(editor.MORE)
                after, limits = editor.m_sheets[3], editor.m_sheets[4]
                assert "both" not in after.m_fields and "weight" not in limits.m_fields
                for sheet, name, value in (
                    (after, "least", "10"), (after, "more", "12"), (after, "both", "after both"),
                    (limits, "goal_neurons", "24"), (limits, "priority", "price"),
                    (limits, "weight", "35"),
                ):
                    assert sheet.m_set(name, value), (name, sheet.m_problem.cget("text"))
                program = Studio.c_Part(editor, "program")
                step = program.m_rows[2]["speech"]
                assert (step.m_least, step.m_more, step.m_both) == (10.0, 12, True)
                goals = step.m_goals
                assert (goals.m_neurons, goals.m_priority, goals.m_lower, goals.m_weight) == (
                    24.0, "price", True, 35.0)
                assert not after.m_set("least", "9999") and "Least time" in (
                    after.m_problem.cget("text"))
                assert editor.m_same()
                noise = Studio.c_Part(editor, "program").m_rows[2]["noise"]
                assert noise.m_goals.m_neurons == 24.0 and noise.m_more == 12
                assert page.m_pick(2, "joined") and not editor.m_sheets[4].m_fields

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.STAGES)
        except Exception:
            raise
        finally:
            pass
