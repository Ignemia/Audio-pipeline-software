"""The stop button ends every training at once."""

import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_round import module
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.process_end import ProcessEnd
from tools.vad_training.quiet_window import QuietWindow
from tools.vad_training.step_folder import StepFolder

SLEEPER = """
import sys, time
from pathlib import Path
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
for folder in sys.argv[1:]:
    EvolutionRunFolder(Path(folder)).m_write_status(state="running", kind="neat")
time.sleep(120)
"""


@pytest.mark.skipif(sys.platform != "win32", reason="the trainings run on Windows")
class TestProcessEnd:
    """With real processes that never listen."""

    WAIT: float = 20.0

    @classmethod
    def c_Begin(cls, *folders: Path) -> subprocess.Popen[bytes]:
        """Start a process that says it trains in these folders."""
        try:
            return subprocess.Popen(
                [sys.executable, "-c", SLEEPER, *map(str, folders)], cwd=Path.cwd(),
                creationflags=QuietWindow.BACKGROUND)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Wait(cls, is_so: Any) -> bool:
        """Return whether something comes true in time."""
        try:
            end = time.time() + cls.WAIT
            while time.time() < end and not is_so():
                time.sleep(0.05)
            return bool(is_so())
        except Exception:
            raise
        finally:
            pass

    def test_ends_only_its_own(self, tmp_path: Path) -> None:
        """A step and its part are one process; other programs and this one are left alone."""
        run = None
        try:
            links = [EvolutionRunFolder(tmp_path / name) for name in (".", "small")]
            run = self.c_Begin(*(link.m_path for link in links))
            assert self.c_Wait(lambda: links[1].m_read_status().get("state") == "running")
            status = links[1].m_read_status()
            assert not ProcessEnd.s_Kill(status["pid"], status["updated"] - 3600.0), "a newer one"
            assert run.poll() is None
            assert ProcessEnd.s_End(tmp_path, "test") and run.wait(5) != 0
            assert all(link.m_read_status()["state"] == "stopped" for link in links)
            assert not ProcessEnd.s_End(tmp_path, "test"), "nothing is at work"
            links[0].m_write_status(state="running")
            assert links[0].m_read_status()["pid"] == os.getpid()
            assert not ProcessEnd.s_End(tmp_path, "test"), "never this program"
            assert [name for name, _ in links[0].m_take_commands()] == ["stop"], "it is asked"
        except Exception:
            raise
        finally:
            if run is not None:
                run.kill()

    def test_the_button_ends_the_round(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """All trainings are gone when the button returns, and the round's process soon after."""
        runs: list[subprocess.Popen[bytes]] = []
        try:
            special, store = Rounds.c_Round(tmp_path)
            special.m_plan(Rounds.c_Program())

            def Spawn(command: list[str], *_: Any) -> subprocess.Popen[bytes]:
                """Begin something that trains until it is ended."""
                runs.append(self.c_Begin(Path(command[command.index("--run") + 1])))
                return runs[-1]

            monkeypatch.setattr(module, "Queue_Spawn", Spawn)
            monkeypatch.setattr(module, "Queue_Has_Room", lambda *_: True)
            codes: list[int] = []
            work = threading.Thread(target=lambda: codes.append(special.m_run(2)), daemon=True)
            work.start()
            window = module.SpecialistRound(store, tmp_path)

            def Rows() -> list[dict[str, Any]]:
                """Return what trains."""
                return [row for steps in window.m_rows() for row in steps.values()
                        if row["state"] == "running"]

            assert self.c_Wait(lambda: len(Rows()) == 2)
            homes: list[StepFolder] = [row["home"] for row in Rows()]
            assert window.m_stop() and not Rows()
            assert all(run.wait(5) != 0 for run in runs)
            work.join(self.WAIT)
            assert codes == [0] and len(runs) == 2 and not window.m_is_active()
            assert all(home.m_done() is None for home in homes), "they can go on"
        except Exception:
            raise
        finally:
            for run in runs:
                run.kill()
