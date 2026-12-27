"""With all goals reached, one more round makes a network smaller without losing a goal."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.program_progress import ProgramProgress
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.smaller_round import SmallerRound
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_settings import TrainingSettings


class TestSmallerRound:
    """What is due is only written down; one test really trains, for seconds."""

    GOAL: ProgramStep = ProgramStep(M.NEAT, 1.0, StepGoals(m_right=75.0))

    @staticmethod
    def c_Facts(right: float, neurons: int, links: int) -> dict[str, Any]:
        """Return what is known about a network that is right in so many percent."""
        try:
            return {"opening_error": 1.0 - right / 100.0, "open_speech": right / 100.0,
                    "open_others": 0.1, "open_noise": 0.2, "neurons": neurons, "links": links}
        except Exception:
            raise
        finally:
            pass

    def m_train(self, root: Path, made: TrainingProgram, facts: dict[str, Any] | None) -> str:
        """Complete the speech round that is due, facts: of its better network; says which."""
        try:
            due = [one for one in ProgramProgress(root, made).m_due()
                   if one[0].m_column == "speech"]
            if not due:
                return ""
            home, step, after = due[0]
            home.m_order(step, after)
            home.m_finish(better=facts is not None)
            if facts is not None:
                EvolutionRunFolder(root / "speech").m_write_status(
                    facts=facts, step=home.m_path.name)
            order = home.m_step()
            assert order is not None
            return f"{home.m_path.name} {order.m_method.value}{' smaller' * order.m_smaller}"
        except Exception:
            raise
        finally:
            pass

    def test_comes_after_the_goals(self, tmp_path: Path) -> None:
        """Once per best network, as HYBRID; then the next stage begins."""
        try:
            root = tmp_path / "round1"
            made = TrainingProgram("one").m_add({"speech": self.GOAL}).m_add({"speech": self.GOAL})
            large, small = self.c_Facts(80.0, 90, 900), self.c_Facts(80.0, 40, 300)
            assert self.m_train(root, made, self.c_Facts(60.0, 90, 900)) == "stage1-1 neat"
            assert self.m_train(root, made, large) == "stage1-2 neat"
            assert not ProgramProgress(root, made).m_state(1, "speech"), "not done yet"
            assert self.m_train(root, made, small) == "stage1-3 hybrid smaller"
            progress = ProgramProgress(root, made)
            assert progress.m_state(1, "speech") == ProgramProgress.MET
            assert progress.m_is_complete(), "stage 2 asks for nothing more"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("neurons", "links", "shrinks", "comes"), [
        (90, 900, True, True), (90, 900, False, False), (2, 20, True, False),
    ])
    def test_only_when_it_helps(
        self, tmp_path: Path, neurons: int, links: int, shrinks: bool, comes: bool
    ) -> None:
        """Not when it is turned off, and not for a size that costs nothing."""
        try:
            made = TrainingProgram("one").m_add({"speech": replace(self.GOAL, m_shrinks=shrinks)})
            self.m_train(tmp_path / "round1", made, self.c_Facts(80.0, neurons, links))
            due = self.m_train(tmp_path / "round1", made, None)
            assert due == ("stage1-2 hybrid smaller" if comes else "")
            assert ProgramProgress(tmp_path / "round1", made).m_is_complete(), "tried once"
            known = TrainingProgram.s_FromDict(made.m_to_dict()).m_rows[0]["speech"]
            assert known.m_shrinks == shrinks and not known.m_smaller
            old = {"method": "neat", "minutes": 5}
            assert ProgramStep.s_FromDict(old).m_shrinks, "programs from before have it too"
        except Exception:
            raise
        finally:
            pass

    def test_no_goal_is_lost(self, tmp_path: Path) -> None:
        """Smaller is better only while all goals are reached; it goes on while that happens."""
        try:
            root = tmp_path / "round1"
            made = TrainingProgram("one").m_add({"speech": self.GOAL})
            StepFolder.s_Store(root / StepFolder.PROGRAM, made.m_to_dict())
            sizes = {"neurons_free": 16, "neurons_most": 48, "neurons_cost": 2,
                     "neurons_beyond": 16, "links_free": 192, "links_most": 384, "links_cost": 4,
                     "links_beyond": 16}
            assert StudioSettings(tmp_path).m_set(
                StudioSettings.SIZES, {StudioSettings.SINGLE: sizes})
            home = StepFolder.s_Of(root, "speech", 1, 2)
            home.m_order(SmallerRound.s_Step(self.GOAL))
            TrainingSettings("hybrid").m_save(home.m_path)
            before, rule = self.c_Facts(80.0, 60, 500), StageRule.s_Of(home)
            keeper = SmallerRound(home, rule, before).m_rule
            small, lost = self.c_Facts(79.0, 40, 300), self.c_Facts(74.0, 10, 50)
            assert keeper.m_rate(small) > keeper.m_rate(before) > keeper.m_rate(lost)
            assert keeper.m_rate(small) == rule.m_rate(small) and keeper.m_quality(lost) < 0.2
            assert keeper.m_to_dict() == rule.m_to_dict(), "no other rule for the window"
            link = EvolutionRunFolder(home.m_path)

            def GoesOn(facts: dict[str, Any]) -> tuple[bool, float]:
                """Return whether it gets more time, and its minutes then."""
                link.m_write_status(facts=facts)
                more = SmallerRound(home, rule, before).m_goes_on()
                return more, TrainingSettings.s_Load(home.m_path, "hybrid").m_get("minutes")

            first = TrainingSettings("hybrid").m_get("minutes")
            assert GoesOn(before) == (False, first) and GoesOn(lost) == (False, first)
            assert GoesOn(small) == (True, first + 1.0)
            assert GoesOn(small) == (False, first + 1.0), "nothing new since then"
        except Exception:
            raise
        finally:
            pass

    def test_really_trains(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A sound's step after its goals, with more time once, and it is not ended early."""
        try:
            pytest.importorskip("neat")
            pytest.importorskip("torch")
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            goal = ProgramStep(M.HYBRID, 0.1, StepGoals(m_right=1.0))
            folder = special.m_plan(TrainingProgram("real").m_add({"singing": goal}))
            home = StepFolder.s_Of(folder, "singing", 1)
            home.m_order(SmallerRound.s_Step(goal))
            asked: list[bool] = []

            def GoesOn(_: SmallerRound) -> bool:
                """Give more time once."""
                asked.append(True)
                plan = TrainingSettings.s_Load(home.m_path, "hybrid")
                assert plan.m_get("simpler") == 80.0 and plan.m_get("larger") == 0.0
                plan.m_change({"minutes": plan.m_get("minutes") + 0.1})
                plan.m_save(home.m_path)
                return len(asked) == 1

            monkeypatch.setattr(SmallerRound, "m_goes_on", GoesOn)
            assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0 and len(asked) == 2
            link = EvolutionRunFolder(home.m_path)
            status = link.m_read_status()
            assert status["trained_seconds"] >= 11.0 and home.m_done() is not None
            assert (home.m_path / link.FRONT_RUNNER).is_file()
            said = RunActivity.s_Read(home.m_path)
            assert said["words"] == "training the winner alone and cutting it" and said["usual"]
            assert not RunActivity.s_Say("something else"), "its process is done with it"
            link.m_write_status(state="running")
            special.__dict__["_SpecialistRound__m_active"] = {str(home.m_path): None}
            assert special.__getattribute__("_SpecialistRound__m_end_early")()
            assert not link.m_take_commands(), "its goals were reached from the beginning"
        except Exception:
            raise
        finally:
            pass
