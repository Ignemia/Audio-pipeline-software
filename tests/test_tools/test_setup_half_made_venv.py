"""Setup notices a .venv without pip and leaves none behind when creating one fails."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WINDOWS = sys.platform == "win32"
SETUP_TIMEOUT_S = 90

# A Python that runs, but whose "-m venv" stops half-way (Debian without python3-venv).
HALF_PYTHON = """#!/bin/sh
if [ "$2" = venv ]; then mkdir -p "$3/bin"; exit 1; fi
echo 3.13
"""
HALF_PYTHON_LAUNCHER = """@echo off
if "%2"=="-m" (
    mkdir "%~4\\Scripts"
    exit /b 1
)
echo 3.13
"""
# A pyenv placeholder: found on PATH, runs nothing.
PLACEHOLDER = "#!/bin/sh\nexit 127\n"


class TestSetupHalfMadeVenv:
    """A copy of the platform's setup script runs in an empty checkout and never gets to pip."""

    @staticmethod
    def c_Run(tmp_path: Path, path: str | None = None) -> str:
        """Run setup; it must fail. Returns what it printed."""
        try:
            script = "setup.ps1" if WINDOWS else "setup.sh"
            command = ["sh"]
            if WINDOWS:
                shell = shutil.which("pwsh") or shutil.which("powershell")
                if not shell:
                    pytest.skip("no PowerShell")
                command = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
            for name in (script, "requirements_hash.ps1", "requirements_hash.sh"):
                shutil.copyfile(ROOT / name, tmp_path / name)
            shutil.copytree(ROOT / "setup_parts", tmp_path / "setup_parts")
            done = subprocess.run(
                [*command, str(tmp_path / script)],
                capture_output=True,
                text=True,
                errors="replace",
                env={**os.environ, **({"PATH": path} if path else {})},
                timeout=SETUP_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            assert done.returncode != 0
            return " ".join((done.stdout + done.stderr).split())
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Tool(folder: Path, name: str, body: str) -> bool:
        """Put a stand-in program on the test's PATH."""
        try:
            folder.mkdir(exist_ok=True)
            (folder / name).write_text(body, encoding="utf-8", newline="\n")
            (folder / name).chmod(0o755)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_a_venv_without_pip_is_broken(self, tmp_path: Path) -> None:
        """Its Python has a supported version, yet every later step would fail."""
        try:
            subprocess.run(
                [sys.executable, "-m", "venv", "--without-pip", str(tmp_path / ".venv")],
                timeout=SETUP_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=True,
            )
            # The stand-in "run stop" ends setup before anything is deleted or installed.
            body = "throw 'stopped by the test'\n" if WINDOWS else "#!/bin/sh\nkill $PPID\n"
            self.c_Tool(tmp_path, "run.ps1" if WINDOWS else "run.sh", body)
            assert ".venv is broken; recreating it" in self.c_Run(tmp_path)
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_creation_leaves_nothing(self, tmp_path: Path) -> None:
        """The next run starts afresh instead of keeping the half-made folder."""
        try:
            tools = tmp_path / "tools-on-path"
            if WINDOWS:
                self.c_Tool(tools, "py.cmd", HALF_PYTHON_LAUNCHER)
            else:
                self.c_Tool(tools, "python3.13", PLACEHOLDER)
                self.c_Tool(tools, "python3.14", HALF_PYTHON)
            output = self.c_Run(tmp_path, f"{tools}{os.pathsep}{os.environ['PATH']}")
            assert "Creating .venv failed" in output
            assert not (tmp_path / ".venv").exists()
        except Exception:
            raise
        finally:
            pass
