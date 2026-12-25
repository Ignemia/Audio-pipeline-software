"""A program that pauses by itself between two stages."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_round import module
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Windows
from tools.vad_training.stage_pause import StagePause
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat


class TestStagePause:
    """No real process is started."""

    def test_pauses_and_goes_on(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """All of stage 1 trains, nothing of stage 2; after going on the rest does."""
        try:
            special, _ = Rounds.c_Round(tmp_path)
            special.m_plan(Rounds.c_Program())
            begun: list[int] = []

            def Spawn(command: list[str], *_: Any) -> Any:
                """A process that ends at once."""
                home = StepFolder(Path(command[command.index("--run") + 1]))
                begun.append(home.m_stage)
                home.m_finish(right=0.8, rating=0.7)
                return SimpleNamespace(poll=lambda: 0)

            monkeypatch.setattr(module, "Queue_Spawn", Spawn)
            monkeypatch.setattr(module, "Queue_Has_Room", lambda *_: True)
            monkeypatch.setattr(module, "Queue_Keep_Awake", bool)
            monkeypatch.setattr(module.TrainingRunQueue, "CHECK_SECONDS", 0.0)
            pause = StagePause(special.m_root)
            assert pause.m_ask(1) and pause.m_asked() == 1 and not pause.m_is_reached(1)
            assert special.m_run(2) == 0 and begun == [1] * 4
            assert pause.m_paused() == 1 and not pause.m_asked() and not special.m_is_complete()
            assert pause.m_go_on(False) and not pause.m_paused()
            assert special.m_run(2) == 0 and special.m_is_complete() and set(begun[4:]) == {2}
        except Exception:
            raise
        finally:
            pass

    def test_what_takes_it_away(self, tmp_path: Path) -> None:
        """Going on keeps a pause still to come; a new program does not."""
        try:
            pause = StagePause(tmp_path)
            assert pause.m_asked() == pause.m_paused() == 0 and not pause.m_is_reached(3)
            assert pause.m_ask(2) and not pause.m_go_on(False) and pause.m_asked() == 2
            assert pause.m_go_on(True) and pause.m_asked() == 0
        except Exception:
            raise
        finally:
            pass

    def test_switch_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """There while a program trains; afterwards the header says that it paused."""
        try:
            special, store = Rounds.c_Round(tmp_path)
            special.m_plan(Rounds.c_Program())
            state = special.m_root / TrainingRunQueue.STATE_FILE
            Queue_Beat(state)
            pause = StagePause(special.m_root)

            def Visit(app: Any, _: Any) -> None:
                """Switch on, off and on; then the program pauses."""
                assert app.m_refresh() and app.m_pause.grid_info() and not app.m_pause.get()
                for wanted in (1, 0, 1):
                    app.m_pause.toggle()
                    assert pause.m_asked() == wanted
                    app.m_refresh()
                    assert app.m_pause.get() == wanted
                assert pause.m_finish()
                state.unlink()
                app.m_refresh()
                assert not app.m_pause.grid_info() and app.m_anew.cget("text")
                told = app._SpecialistStudio__m_state.cget("text")
                assert told.startswith("Paused after stage 1"), told

            assert Windows().m_visit(store.m_root, monkeypatch, Visit)
        except Exception:
            raise
        finally:
            pass
