"""The clean stop of run.ps1 presses Ctrl+Break only in a console of the server alone."""

import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TIMEOUT_S = 60


@pytest.mark.skipif(sys.platform != "win32", reason="consoles are a matter of Windows")
class TestStopRequest:
    """test_run_script.py checks the other half: a server alone in its console ends cleanly."""

    def test_a_console_with_another_program_gets_no_key(self) -> None:
        """Ctrl+Break would end that program too, for example the terminal of a user."""
        wait = "import time; time.sleep(300)"
        outer = f"import subprocess, sys; subprocess.run([sys.executable, '-c', {wait!r}])"
        other = subprocess.Popen(
            [sys.executable, "-c", outer], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        try:
            time.sleep(1)  # until the second process is in the console too
            tool = str(ROOT / "tools" / "stop_request" / "__init__.py")
            asked = subprocess.run(
                [sys.executable, tool, str(other.pid)],
                timeout=TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            assert asked.returncode == 1
            assert other.poll() is None
        except Exception:
            raise
        finally:
            subprocess.run(
                ["taskkill", "/PID", str(other.pid), "/T", "/F"],
                capture_output=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            other.wait(timeout=TIMEOUT_S)
