"""Setup names the true reason before it deletes and rebuilds .venv."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SETUP_TIMEOUT_S = 90

# The stand-in "run stop" ends setup right after the reason: nothing is deleted or installed.
STOP_STUBS = {
    "setup.ps1": ("run.ps1", "throw 'stopped by the test'\n"),
    "setup.sh": ("run.sh", "#!/bin/sh\nkill $PPID\n"),
}


class TestSetupRebuildReason:
    """A copy of the platform's setup script runs in an empty checkout with its own .venv."""

    @staticmethod
    def c_Run(tmp_path: Path, options: list[str]) -> str:
        """Run the setup script up to the deletion of .venv and return what it printed."""
        try:
            script = "setup.ps1" if sys.platform == "win32" else "setup.sh"
            command = ["sh"]
            if sys.platform == "win32":
                shell = shutil.which("pwsh") or shutil.which("powershell")
                if not shell:
                    pytest.skip("no PowerShell")
                command = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
            shutil.copyfile(ROOT / script, tmp_path / script)
            for shared in ("requirements_hash.ps1", "requirements_hash.sh"):
                shutil.copyfile(ROOT / shared, tmp_path / shared)
            shutil.copytree(ROOT / "setup_parts", tmp_path / "setup_parts")
            name, body = STOP_STUBS[script]
            (tmp_path / name).write_text(body, encoding="utf-8", newline="\n")
            (tmp_path / name).chmod(0o755)
            done = subprocess.run(
                [*command, str(tmp_path / script), *options],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=SETUP_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            assert done.returncode != 0
            assert (tmp_path / ".venv").is_dir()
            return " ".join((done.stdout + done.stderr).split())
        except Exception:
            raise
        finally:
            pass

    def test_requested_rebuild_is_named(self, tmp_path: Path) -> None:
        """--rebuild with a working .venv does not call its Python unsupported."""
        try:
            subprocess.run(
                [sys.executable, "-m", "venv", "--without-pip", str(tmp_path / ".venv")],
                timeout=SETUP_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=True,
            )
            output = self.c_Run(tmp_path, ["--rebuild"])
            assert "as asked (--rebuild)" in output
            assert "supported:" not in output
        except Exception:
            raise
        finally:
            pass

    def test_broken_environment_is_named(self, tmp_path: Path) -> None:
        """A .venv without an interpreter is called broken."""
        try:
            (tmp_path / ".venv").mkdir()
            output = self.c_Run(tmp_path, [])
            assert ".venv is broken; recreating it" in output
        except Exception:
            raise
        finally:
            pass
