"""Stages go on until every network has reached its goals."""

from pathlib import Path

import pytest

from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.program_progress import ProgramProgress
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_program import TrainingProgram


class TestProgramProgress:
    """Rounds are only written down, nothing trains."""

    @staticmethod
    def c_Reach(folder: Path, sound: str, right: float) -> bool:
        """Let the best network of a sound be right in so many percent."""
        try:
            facts = {"opening_error": 1.0 - right / 100.0, "open_speech": right / 100.0,
                     "open_others": 0.1, "open_noise": 0.2}
            return EvolutionRunFolder(folder / sound).m_write_status(facts=facts)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Due(folder: Path, program: TrainingProgram) -> list[tuple[str, int, int]]:
        """Return (network, stage, round) of everything that may train now."""
        try:
            return [(home.m_column, home.m_stage, home.m_turn)
                    for home, _, _ in ProgramProgress(folder, program).m_due()]
        except Exception:
            raise
        finally:
            pass

    def m_train(self, folder: Path, program: TrainingProgram, column: str, **facts: float) -> int:
        """Complete the round of a network that is due; returns its number."""
        try:
            for home, step, after in ProgramProgress(folder, program).m_due():
                if home.m_column == column:
                    home.m_order(step, after)
                    home.m_finish(**facts)
                    return home.m_turn
            return 0
        except Exception:
            raise
        finally:
            pass

    def test_repeats_until_all_goals_are_met(self, tmp_path: Path) -> None:
        """Whoever is there waits; the next stage begins when the last one is."""
        try:
            goal = ProgramStep(M.NEAT, 1.0, StepGoals(m_right=75.0, m_own=74.0))
            made = TrainingProgram("mine").m_add({"speech": goal, "whisper": goal})
            made.m_add({"speech": ProgramStep(M.GRU, 1.0, StepGoals(m_right=90.0))})
            assert self.c_Due(tmp_path, made) == [("speech", 1, 1), ("whisper", 1, 1)]
            self.c_Reach(tmp_path, "speech", 80.0)
            self.m_train(tmp_path, made, "speech")
            self.c_Reach(tmp_path, "whisper", 60.0)
            for turn in (1, 2, 3):
                assert self.m_train(tmp_path, made, "whisper") == turn
                assert self.c_Due(tmp_path, made) == [("whisper", 1, turn + 1)]
            progress = ProgramProgress(tmp_path, made)
            assert progress.m_state(1, "speech") == ProgramProgress.MET
            assert progress.m_values(1, "whisper")["right"] == 60.0
            self.c_Reach(tmp_path, "whisper", 75.0)
            assert self.c_Due(tmp_path, made) == [("speech", 2, 1)]
            self.c_Reach(tmp_path, "speech", 91.0)
            assert ProgramProgress(tmp_path, made).m_is_complete(), "reached before it began"
        except Exception:
            raise
        finally:
            pass

    def test_gives_up(self, tmp_path: Path) -> None:
        """After its most rounds, or after three that failed; the others are not kept waiting."""
        try:
            goal = StepGoals(m_right=99.0)
            made = TrainingProgram("mine").m_add({
                "speech": ProgramStep(M.NEAT, 1.0, goal, 2),
                "noise": ProgramStep(M.NEAT, 1.0, goal),
            })
            for turn in (1, 2):
                assert self.m_train(tmp_path, made, "speech") == turn
            for turn in (1, 2, 3):
                assert self.m_train(tmp_path, made, "noise", failed=True) == turn
            progress = ProgramProgress(tmp_path, made)
            assert progress.m_is_complete()
            assert progress.m_state(1, "speech") == ProgramProgress.LIMIT
            assert progress.m_state(1, "noise") == ProgramProgress.FAILED
            made.m_rows[0]["speech"] = ProgramStep(M.NEAT, 1.0, goal, 5)
            assert self.c_Due(tmp_path, made) == [("speech", 1, 3)], "more were allowed later"
        except Exception:
            raise
        finally:
            pass

    def test_joined_goal_sends_the_sounds_back(self, tmp_path: Path) -> None:
        """A whole network that is not good enough: its sounds train again, then it is joined."""
        try:
            made = TrainingProgram("mine").m_add({
                "speech": ProgramStep(M.HYBRID, 1.0),
                "joined": ProgramStep(M.JOIN, 1.0, StepGoals(m_rating=80.0)),
            })
            self.m_train(tmp_path, made, "speech")
            assert self.m_train(tmp_path, made, "joined", rating=0.7) == 1
            assert self.c_Due(tmp_path, made) == [("speech", 1, 2)]
            self.m_train(tmp_path, made, "speech")
            assert self.m_train(tmp_path, made, "joined", rating=0.81) == 2
            assert ProgramProgress(tmp_path, made).m_is_complete()
        except Exception:
            raise
        finally:
            pass

    def test_goals_in_words(self) -> None:
        """The farthest goal is named; a size must be small; nonsense is refused."""
        try:
            goals = StepGoals(m_right=75.0, m_own=90.0)
            values: dict[str, float | None] = {"right": 74.0, "own": 71.0}
            assert goals.m_words(values) == "own sound 71 of 90 %"
            assert goals.m_words({}).startswith("until ")
            assert goals.m_missing(values) == {"right": 1.0, "own": 19.0}
            assert not StepGoals().m_is_met(values), "nothing asked is nothing reached"
            size = StepGoals(m_size=30.0)
            assert size.m_is_met({"size": 29.0}) and not size.m_is_met({"size": 31.0})
            assert StepGoals.s_FromDict(goals.m_to_dict()) == goals
            for raw in ({"right": 101.0}, {"beauty": 5.0}, {"own": -1.0}):
                with pytest.raises(ValueError):
                    StepGoals.s_FromDict(raw)
        except Exception:
            raise
        finally:
            pass
