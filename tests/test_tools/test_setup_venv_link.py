"""Setup never deletes or rebuilds a .venv that is a link to another folder."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SETUP_TIMEOUT_S = 90


class TestSetupVenvLink:
    """The linked folder here holds no interpreter, which used to mean "rebuild it"."""

    @staticmethod
    def c_Run(script: str, command: list[str], tmp_path: Path) -> subprocess.CompletedProcess[str]:
        """Copy a setup script beside a linked .venv and run it."""
        try:
            checkout = tmp_path / "checkout"
            other = tmp_path / "other-venv"
            checkout.mkdir()
            other.mkdir()
            (other / "sentinel.txt").write_text("keep", encoding="utf-8")
            shutil.copyfile(ROOT / script, checkout / script)
            for shared in ("requirements_hash.ps1", "requirements_hash.sh"):
                shutil.copyfile(ROOT / shared, checkout / shared)
            shutil.copytree(ROOT / "setup_parts", checkout / "setup_parts")
            if sys.platform == "win32":
                import _winapi

                _winapi.CreateJunction(str(other), str(checkout / ".venv"))
            else:
                os.symlink(other, checkout / ".venv", target_is_directory=True)
            return subprocess.run(
                [*command, str(checkout / script)],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=SETUP_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_AssertLeftAlone(done: subprocess.CompletedProcess[str], tmp_path: Path) -> bool:
        """Setup failed with the reason and both the link and its target are as before."""
        try:
            output = done.stdout + done.stderr
            assert done.returncode != 0
            assert "will not delete or rebuild it" in " ".join(output.split())
            assert sorted(p.name for p in (tmp_path / "other-venv").iterdir()) == ["sentinel.txt"]
            assert (tmp_path / "checkout" / ".venv" / "sentinel.txt").is_file()
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(sys.platform != "win32", reason="setup.ps1 is the Windows script")
    def test_windows_setup_leaves_a_linked_venv_alone(self, tmp_path: Path) -> None:
        """A junction to an unusable folder stops setup.ps1."""
        try:
            shell = shutil.which("pwsh") or shutil.which("powershell")
            if not shell:
                pytest.skip("no PowerShell")
            command = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
            self.c_AssertLeftAlone(self.c_Run("setup.ps1", command, tmp_path), tmp_path)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(sys.platform == "win32", reason="setup.sh is the Linux and macOS script")
    def test_shell_setup_leaves_a_linked_venv_alone(self, tmp_path: Path) -> None:
        """A symlink to an unusable folder stops setup.sh."""
        try:
            self.c_AssertLeftAlone(self.c_Run("setup.sh", ["sh"], tmp_path), tmp_path)
        except Exception:
            raise
        finally:
            pass
