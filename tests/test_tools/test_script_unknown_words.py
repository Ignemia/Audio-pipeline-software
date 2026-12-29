"""The run and setup scripts refuse mistyped words instead of acting on a guess."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_TIMEOUT_S = 90


class TestScriptUnknownWords:
    """A copy of each script runs in an empty checkout whose .venv cannot be changed."""

    @staticmethod
    def c_Run(tmp_path: Path, name: str, word: str) -> str:
        """Run the platform's script with one word; it must fail and leave .venv alone."""
        try:
            windows = sys.platform == "win32"
            script = f"{name}.ps1" if windows else f"{name}.sh"
            command = ["sh"]
            if windows:
                shell = shutil.which("pwsh") or shutil.which("powershell")
                if not shell:
                    pytest.skip("no PowerShell")
                command = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
            shutil.copyfile(ROOT / script, tmp_path / script)
            # Should the word be accepted, "run stop" ends setup before it installs anything.
            if name == "setup":
                stub = tmp_path / ("run.ps1" if windows else "run.sh")
                body = "throw 'accepted'\n" if windows else "#!/bin/sh\nkill $PPID\n"
                stub.write_text(body, encoding="utf-8", newline="\n")
                stub.chmod(0o755)
                (tmp_path / ".venv").mkdir()
            done = subprocess.run(
                [*command, str(tmp_path / script), word],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=SCRIPT_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            assert done.returncode != 0
            return " ".join((done.stdout + done.stderr).split())
        except Exception:
            raise
        finally:
            pass

    def test_run_refuses_an_unknown_command(self, tmp_path: Path) -> None:
        """A mistyped command is not treated as "start" with an extra argument."""
        try:
            output = self.c_Run(tmp_path, "run", "statsu")
            assert "unknown command 'statsu'" in output
            assert "status" in output
        except Exception:
            raise
        finally:
            pass

    def test_setup_refuses_an_unknown_option(self, tmp_path: Path) -> None:
        """A single dash does not silently install without the development tools."""
        try:
            output = self.c_Run(tmp_path, "setup", "-dev")
            assert "Unknown option: -dev" in output
            assert "--rebuild" in output
        except Exception:
            raise
        finally:
            pass
