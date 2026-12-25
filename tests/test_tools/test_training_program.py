"""Training programs: saving, order, goals, what cannot be played, and how long it takes."""

from pathlib import Path
from typing import Any

import pytest

from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.program_library import ProgramLibrary
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.sound_plan import SoundPlan
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_program import TrainingProgram


class TestTrainingProgram:
    """Only the table; nothing is trained."""

    def test_order(self) -> None:
        """Sounds go by their place, the whole network comes last."""
        try:
            made = TrainingProgram("mine").m_add({
                "small": ProgramStep(), "joined": ProgramStep(M.JOIN),
                "speech": ProgramStep(m_place=3), "noise": ProgramStep(m_place=1),
                "whisper": ProgramStep(m_place=3), "singing": ProgramStep(m_place=2),
            })
            made.m_add({"speech": ProgramStep(M.GRU)})
            names = [[column for column, _ in steps] for steps in made.m_stages()]
            whole = ["noise", "singing", "speech", "whisper", "joined", "small"]
            assert names == [whole, ["speech"]]
        except Exception:
            raise
        finally:
            pass

    def test_saved_and_read_again(self, tmp_path: Path) -> None:
        """Nothing gets lost, similar names do not mix, and damaged files are left out."""
        try:
            library = ProgramLibrary(tmp_path)
            standard = library.m_names()
            assert standard[0] == ProgramLibrary.STANDARD and len(standard) == 3
            goals = StepGoals(m_right=92.5, m_own=80.0)
            made = TrainingProgram("a/b").m_add(
                {"speech": ProgramStep(M.NEAT, 7.5, goals, 6, True, 4)})
            made.m_sounds["singing"], made.m_sure = SoundPlan(200.0, 300.0, 0.7, 0.2), 0.9
            assert library.m_save(made).is_file()
            library.m_save(TrainingProgram("a b").m_add({"noise": ProgramStep()}))
            again = library.m_load("a/b")
            assert again.m_to_dict() == made.m_to_dict() and again.m_rows == made.m_rows
            assert again.m_sounds == made.m_sounds
            (tmp_path / "programs" / "zzz.json").write_text("[", encoding="utf-8")
            assert set(library.m_names()) == {*standard, "a/b", "a b"}
            with pytest.raises(ValueError, match="there is no program"):
                library.m_load("nobody")
            with pytest.raises(ValueError, match="A name needs"):
                library.m_save(TrainingProgram("  "))
        except Exception:
            raise
        finally:
            pass

    def test_standard_programs(self) -> None:
        """All three can be played from nothing; every stage of the standard one asks for more."""
        try:
            for name in (ProgramLibrary.STANDARD, ProgramLibrary.HYBRID_ONLY, ProgramLibrary.SHORT):
                assert ProgramLibrary.s_Standard(name).m_problem() == ""
            made = ProgramLibrary.s_Standard(ProgramLibrary.STANDARD)
            first = [steps[0][1] for steps in made.m_stages()]
            assert [step.m_method for step in first] == [M.NEAT, M.HYBRID, M.GRU]
            assert [step.m_goals.m_right for step in first] == [75.0, 85.0, 92.5]
            assert all(step.m_most == 0 for step in first), "until it is reached"
            assert made.m_minutes(4) == 3 * 20 + 60 and made.m_minutes(1) == 12 * 20 + 60
            assert made.m_minutes(3) == 3 * 40 + 60 and made.m_minutes(3, first=2) == 100
            sounds = made.m_sounds
            assert (sounds["speech"].m_own, sounds["speech"].m_others) == (0.6, 0.3)
            assert (sounds["noise"].m_own, sounds["noise"].m_others) == (0.5, 0.5)
        except Exception:
            raise
        finally:
            pass

    def test_what_cannot_be_played(self) -> None:
        """Empty, joining without a network, shrinking without joining, too long, bad values."""
        try:
            assert "empty" in TrainingProgram().m_problem()
            joined = {"joined": ProgramStep(M.JOIN)}
            made = TrainingProgram().m_add({"speech": ProgramStep(), **joined})
            assert "whisper, singing, noise" in made.m_problem()
            assert made.m_problem({"whisper", "singing", "noise"}) == ""
            assert "joined network" in TrainingProgram().m_add({"small": ProgramStep()}).m_problem()
            many = TrainingProgram()
            for _ in range(TrainingProgram.STAGES_MOST + 1):
                many.m_add({"noise": ProgramStep()})
            assert "too many" in many.m_problem()
            alone = TrainingProgram().m_add(
                {"joined": ProgramStep(M.JOIN, m_goals=StepGoals(m_rating=80.0))})
            assert "sounds train in" in alone.m_problem(set(TrainingProgram.SOUNDS))
            for column, step in (("small", ProgramStep(M.GRU)), ("speech", ProgramStep(M.JOIN)),
                                 ("music", ProgramStep()),
                                 ("noise", ProgramStep(m_goals=StepGoals(m_noise=80.0))),
                                 ("small", ProgramStep(m_goals=StepGoals(m_own=80.0)))):
                with pytest.raises(ValueError):
                    TrainingProgram().m_add({column: step})
            for wrong in ({"minutes": 0.5}, {"goals": {"right": 101.0}}, {"place": 7},
                          {"most": -1}):
                raw: dict[str, Any] = {**ProgramStep().m_to_dict(), **wrong}
                with pytest.raises(ValueError, match="must be from"):
                    ProgramStep.s_FromDict(raw)
            for values in ((5.0,), (2500.0,), (0.0, -1.0), (0.0, 0.0, 1.0), (0.0, 0.0, 0.8, 0.3)):
                with pytest.raises(ValueError):
                    SoundPlan(*values)
        except Exception:
            raise
        finally:
            pass
