"""The time until the next round of a network, on its card and beside its drawing."""

from pathlib import Path
from typing import Any

import pytest

from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.models_page.utils import Models_Facts
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.round_time import RoundTime
from tools.vad_training.sound_trainer import SoundTrainer
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals


class TestRoundTime:
    """Rows as SpecialistRound makes them."""

    def test_a_gru_has_its_copy_ahead(self, tmp_path: Path) -> None:
        """First its training and the copy, then only what the copy has left."""
        try:
            home = StepFolder.s_Of(tmp_path, "speech", 1)
            row: dict[str, Any] = {"step": ProgramStep(M.GRU, 20.0), "state": "running",
                                   "status": {"state": "running"}, "rest": 600.0, "home": home}
            assert RoundTime.s_Left(row) == 600.0 + 300.0
            row["rest"] = None
            assert RoundTime.s_Left(row) is None
            row["status"] = {"state": "finished"}
            assert RoundTime.s_Left(row) == 300.0, "the copy has not begun"
            EvolutionRunFolder(home.m_path / SoundTrainer.SMALL).m_write_status(
                state="running", kind="hybrid", budget_seconds=300.0, trained_seconds=100.0)
            assert RoundTime.s_Left(row) == pytest.approx(200.0, abs=5.0)
            row.update(state="finished", rest=None)
            assert RoundTime.s_Left(row) is None
            row.update(step=ProgramStep(M.NEAT, 20.0), state="running", rest=70.0)
            assert RoundTime.s_Left(row) == 70.0
            assert RoundTime.s_Left({}) is None
        except Exception:
            raise
        finally:
            pass

    def test_beside_the_drawing(self, tmp_path: Path) -> None:
        """The facts about a training that goes on tell the time too."""
        try:
            home = StepFolder.s_Of(tmp_path, "speech", 1)
            home.m_order(ProgramStep(M.NEAT, 20.0))
            entry = {"goals": StepGoals(), "whole": None, "most": 0.0, "score": None, "done": None,
                     "values": {}, "method": "NEAT", "failed": False, "home": home}
            row = {"at": "Generation 3", "state": "running", "rest": 600.0, "status": {}}
            told = Models_Facts("speech", entry, row, None)
            assert "This round ends in about 10 min, or when all goals are reached" in told, told
            assert "ends in" not in Models_Facts("speech", entry, {**row, "rest": None}, None)
        except Exception:
            raise
        finally:
            pass

    def test_words(self) -> None:
        """Short on the card, a sentence beside the drawing."""
        try:
            told = {None: "", 20.0: "under 1 min left", 1440.0: "24 min left",
                    3599.0: "1:00 h left", 3900.0: "1:05 h left"}
            assert {left: RoundTime.s_Short(left) for left in told} == told
            assert RoundTime.s_Words(3900.0) == (
                "This round ends in about 1 h 05 min, or when all goals are reached")
            assert RoundTime.s_Words(60.0, True).endswith(RoundTime.LONGER)
            assert RoundTime.s_Words(None) == "" and "under a minute" in RoundTime.s_Words(1.0)
        except Exception:
            raise
        finally:
            pass
