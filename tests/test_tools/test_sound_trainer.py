"""A step that was stopped goes on where it was, whatever its method."""

import threading
import time
from pathlib import Path

import pytest

from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.sound_trainer import SoundTrainer
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_program import TrainingProgram

pytest.importorskip("neat")
pytest.importorskip("torch")


class TestSoundTrainer:
    """The training is real, short, and on the processor."""

    PATIENCE_S: float = 60.0

    @staticmethod
    def c_StopIn(path: Path) -> threading.Thread:
        """Send the stop command as soon as the training in path has something to show."""
        try:
            def Watch() -> bool:
                """Wait for the first generation; copying writes only its time."""
                ends = time.monotonic() + TestSoundTrainer.PATIENCE_S
                while time.monotonic() < ends:
                    told = EvolutionRunFolder(path).m_read_status()
                    copies = path.name == SoundTrainer.SMALL and told.get("state") == "running"
                    if copies or (path / EvolutionRunStore.HISTORY_FILE).is_file():
                        EvolutionRunFolder(path).m_send_command(EvolutionRunFolder.STOP, "test")
                        return True
                    time.sleep(0.02)
                return False

            thread = threading.Thread(target=Watch, daemon=True)
            thread.start()
            return thread
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("method", "part"), [
        (M.NEAT, ""), (M.HYBRID, ""), (M.GRU, ""), (M.GRU, SoundTrainer.SMALL),
    ])
    def test_stopped_step_goes_on(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: M, part: str
    ) -> None:
        """Nothing is handed on after a stop; the second start ends the step."""
        try:
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            program = TrainingProgram("real")
            program.m_add({"singing": ProgramStep(method, 0.4)})
            home = StepFolder.s_Of(special.m_plan(program), "singing", 1)
            home.m_order(program.m_stages()[0][0][1])
            watcher = self.c_StopIn(home.m_path / part)
            SpecialistRound.s_Work(home.m_path, tmp_path)
            watcher.join(1.0)
            state = EvolutionRunFolder(home.m_path / part).m_read_status().get("state")
            assert state == "stopped" and home.m_done() is None
            trained = home.m_path / "champion.pt"
            before = trained.stat().st_mtime_ns if part else 0
            assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
            assert home.m_done() is not None
            aside = list(home.m_path.glob(f"{SoundTrainer.EARLIER}*"))
            assert len(aside) == int(method == M.GRU and not part)
            if part:
                assert trained.stat().st_mtime_ns == before, "the GRU is not trained again"
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()
