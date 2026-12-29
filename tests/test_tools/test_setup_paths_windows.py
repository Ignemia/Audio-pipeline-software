"""setup.ps1 asks, installs with winget, lists or explains Docker; every program is a stand-in."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SETUP_TIMEOUT_S = 90
WINGET_PYTHON = "install -e --id Python.Python.3.13 --source winget --scope user --architecture x64"
WINGET_NODE = "install -e --id OpenJS.NodeJS.LTS --source winget"

# Each stand-in winget call puts everything of "later" where a new terminal would find it.
WINGET = """@echo winget %*>> "%~dp0calls.log"
@echo The licence question is shown here
@copy /y "%~dp0..\\later\\*" "%~dp0..\\installed" > nul
"""
# Has a supported version, and ends setup when the .venv is to be made.
PYTHON_LAUNCHER = '@if "%2"=="-m" exit /b 1\n@echo 3.13\n'
NODE = "@echo v{version}\n"

# The real PATH of this computer would bring the real programs back.
SEARCH_PATH = 'function Update-SearchPath { $env:Path = "$env:Path;$Root\\installed" }\n'
WITH_TERMINAL = "\nfunction Test-Terminal { return $true }\n"


@pytest.mark.skipif(sys.platform != "win32", reason="setup.ps1 is the Windows script")
class TestSetupPathsWindows:
    """A copy of the script runs in an empty checkout and stops at the .venv at the latest."""

    @pytest.fixture
    def m_checkout(self, tmp_path: Path) -> Path:
        """A checkout without Python and Node.js, whose winget brings both."""
        try:
            checkout = tmp_path / "Audio (copy) R&D"
            for folder in ("tools-on-path", "installed", "later"):
                (checkout / folder).mkdir(parents=True)
            for name in ("setup.ps1", "requirements_hash.ps1"):
                shutil.copyfile(ROOT / name, checkout / name)
            shutil.copytree(ROOT / "setup_parts", checkout / "setup_parts")
            files = {
                "setup_parts/search_path.ps1": SEARCH_PATH,
                "tools-on-path/winget.cmd": WINGET,
                "later/py.cmd": PYTHON_LAUNCHER,
                "later/node.cmd": NODE.format(version="24.1.0"),
                "later/npm.cmd": "@exit /b 0\n",
            }
            for name, text in files.items():
                (checkout / name).write_text(text, encoding="utf-8")
            return checkout
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Setup(checkout: Path, *options: str, answers: str | None = None) -> tuple[int, str]:
        """Run setup; with answers there is somebody at a terminal who types them."""
        try:
            shell = shutil.which("pwsh") or shutil.which("powershell")
            if not shell:
                pytest.skip("no PowerShell")
            if answers is not None:
                with (checkout / "setup_parts/setup_paths.ps1").open(
                    "a", encoding="utf-8"
                ) as parts:
                    parts.write(WITH_TERMINAL)
            system = Path(os.environ["SYSTEMROOT"]) / "System32"
            done = subprocess.run(
                [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
                + [str(checkout / "setup.ps1"), *options],
                input=answers or "",
                capture_output=True,
                text=True,
                errors="replace",
                env={
                    **os.environ,
                    "PATH": f"{checkout / 'tools-on-path'};{system}",
                    # Where Python and its launcher are looked up besides PATH
                    "LOCALAPPDATA": str(checkout),
                    "WINDIR": str(checkout),
                },
                timeout=SETUP_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            return done.returncode, " ".join((done.stdout + done.stderr).split())
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_WingetCalls(checkout: Path) -> list[str]:
        """What winget was asked for."""
        try:
            log = checkout / "tools-on-path" / "calls.log"
            lines = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
            return [line.removeprefix("winget ").strip() for line in lines]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("answers", [None, "x\ni\n"])
    def test_install_gets_what_is_missing_and_goes_on(
        self, m_checkout: Path, answers: str | None
    ) -> None:
        """--install, or "i" in the menu; the new programs are found in the same terminal."""
        try:
            options = ["--install"] if answers is None else []
            _, output = self.c_Setup(m_checkout, *options, answers=answers)
            assert self.c_WingetCalls(m_checkout) == [WINGET_PYTHON, WINGET_NODE]
            assert "The licence question is shown here" in output, "not hidden from the user"
            assert "keep this window open" in output
            assert "Creating .venv with py -3.13" in output
            assert ("How do you want to go on?" in output) == (answers is not None)
        except Exception:
            raise
        finally:
            pass

    def test_only_an_old_node_is_replaced(self, m_checkout: Path) -> None:
        """A supported Python stays as it is; the way out is named when winget did not help."""
        try:
            shutil.copy(m_checkout / "later/py.cmd", m_checkout / "tools-on-path/py.cmd")
            for name, text in (("node.cmd", NODE.format(version="22.17.1")), ("npm.cmd", "@rem\n")):
                (m_checkout / "tools-on-path" / name).write_text(text, encoding="utf-8")
            code, output = self.c_Setup(m_checkout, "--manual")
            assert code == 1 and self.c_WingetCalls(m_checkout) == []
            assert "Node.js 22.18 or later (found: 22.17.1)" in output
            assert "https://nodejs.org/en/download" in output and "python.org" not in output
            _, output = self.c_Setup(m_checkout, "--install")
            assert self.c_WingetCalls(m_checkout) == [WINGET_NODE]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("system", "is_enough"), [("win-amd64", True), ("win32", False), ("win-arm64", False)]
    )
    def test_only_an_x64_python_counts(
        self, m_checkout: Path, system: str, is_enough: bool
    ) -> None:
        """pip finds no onnxruntime-directml for the others, long after setup accepted them."""
        try:
            for name in ("py", "python"):
                stand_in = m_checkout / "tools-on-path" / f"{name}.cmd"
                stand_in.write_text(f"@echo 3.13 {system}\n", encoding="utf-8")
            _, output = self.c_Setup(m_checkout, "--manual")
            assert (f"(found: 3.13 {system})" in output) is not is_enough, output
            assert ("python.org" in output) is not is_enough
        except Exception:
            raise
        finally:
            pass

    def test_nobody_is_asked_without_a_terminal(self, m_checkout: Path) -> None:
        """Nothing is installed on a guess either; the message names both ways."""
        try:
            code, output = self.c_Setup(m_checkout)
            assert code == 1
            assert "How do you want" not in output and self.c_WingetCalls(m_checkout) == []
            assert "--install" in output and "--manual" in output
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("answers", "words"), [("q\n", "nothing was changed"), ("m\n", "python.org")]
    )
    def test_the_other_answers_change_nothing(
        self, m_checkout: Path, answers: str, words: str
    ) -> None:
        """Docker is not offered, because it does not run here."""
        try:
            code, output = self.c_Setup(m_checkout, answers=answers)
            assert code == 1 and words in output
            assert "in Docker" not in output
            assert self.c_WingetCalls(m_checkout) == [] and not (m_checkout / ".venv").exists()
        except Exception:
            raise
        finally:
            pass

    def test_docker_is_offered_with_its_limits(self, m_checkout: Path) -> None:
        """Only when it answers; choosing it shows the limits and recommends the installation."""
        try:
            code, output = self.c_Setup(m_checkout, "--docker")
            assert code == 1 and "Docker does not answer" in output
            docker = m_checkout / "tools-on-path" / "docker.cmd"
            docker.write_text("@exit /b 0\n", encoding="utf-8")
            code, output = self.c_Setup(m_checkout, answers="d\n")
            assert code == 0 and "in Docker instead" in output
            assert "only the default microphone" in output
            assert "Recommended instead: .\\setup.ps1 --install" in output
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("new_name", "old_name", "port"),
        [("", "", "8765"), ("", "9001", "9001"), ("9002", "9001", "9002")],
    )
    def test_docker_names_the_port_that_compose_publishes(
        self,
        m_checkout: Path,
        monkeypatch: pytest.MonkeyPatch,
        new_name: str,
        old_name: str,
        port: str,
    ) -> None:
        """The new variable, else the old one, else the default; empty counts as not set."""
        try:
            monkeypatch.setenv("SIMPLY_VOICE_HTTP_PORT", new_name)
            monkeypatch.setenv("RESONANT_HTTP_PORT", old_name)
            docker = m_checkout / "tools-on-path" / "docker.cmd"
            docker.write_text("@exit /b 0\n", encoding="utf-8")
            code, output = self.c_Setup(m_checkout, "--docker")
            assert code == 0 and f"http://127.0.0.1:{port}/" in output
        except Exception:
            raise
        finally:
            pass

    def test_two_paths_at_once_are_refused(self, m_checkout: Path) -> None:
        """Setup cannot know which one was meant."""
        try:
            code, output = self.c_Setup(m_checkout, "--install", "--docker")
            assert code == 2 and "Choose only one" in output
        except Exception:
            raise
        finally:
            pass
