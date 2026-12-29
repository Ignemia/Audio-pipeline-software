"""run.ps1 / run.sh start, stop and restart a stand-in server in a copy of the checkout."""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WINDOWS = sys.platform == "win32"
SCRIPT_TIMEOUT_S = 180
SCRIPT_FILES = (
    "run.ps1",
    "setup.ps1",
    "requirements_hash.ps1",
    "run.sh",
    "setup.sh",
    "requirements_hash.sh",
)

# Answers /api/health, notes its arguments and ends by itself should a test leave it behind.
SERVER = '''
import http.server, json, os, pathlib, signal, sys, threading
root = pathlib.Path(__file__).resolve().parent
(root / "arguments.json").write_text(json.dumps(sys.argv[1:]), encoding="utf-8")
print("said on stdout")
print("said on stderr", file=sys.stderr)
def end(*_):  # as the app does
    (root / "ended.txt").write_text("cleanly", encoding="utf-8")
    os._exit(0)
signal.signal(signal.SIGINT, end)
if hasattr(signal, "SIGBREAK"):
    signal.signal(signal.SIGBREAK, end)
threading.Timer(300, lambda: os._exit(3)).start()
class Answer(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"{}")
    def log_message(self, *args):
        pass
port = int(sys.argv[sys.argv.index("-w") + 1])
http.server.HTTPServer(("127.0.0.1", port), Answer).serve_forever()
'''

# Stands in for tools/frontend_builder: notes its target and whether the server ran by then, and
# ends with the code in builder-code.
BUILDER = '''
import pathlib, sys
root = pathlib.Path(__file__).resolve().parents[2]
when = "after" if (root / "arguments.json").exists() else "before"
with open(root / "builder.log", "a", encoding="utf-8") as log:
    log.write(f"{sys.argv[1]} {when} the start\\n")
code = root / "builder-code"
sys.exit(int(code.read_text()) if code.exists() and sys.argv[1] == "webapp" else 0)
'''

# Found before a real pip, because setup starts Python in the checkout. Installs nothing.
PIP = '''
import pathlib, sys
with open(pathlib.Path(__file__).resolve().parents[1] / "pip.log", "a", encoding="utf-8") as log:
    log.write(" ".join(sys.argv[1:]) + "\\n")
sys.exit(1 if sys.argv[1] == "show" else 0)
'''


class TestRunScript:
    """The folder name has a space, brackets and an ampersand, as a real one may."""

    @staticmethod
    def c_Command(checkout: Path, name: str = "run") -> list[str]:
        """The platform's run or setup script as a command."""
        try:
            if not WINDOWS:
                return ["sh", str(checkout / f"{name}.sh")]
            shell = shutil.which("pwsh") or shutil.which("powershell")
            if not shell:
                pytest.skip("no PowerShell")
            script = str(checkout / f"{name}.ps1")
            return [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Call(
        checkout: Path, *words: str, name: str = "run"
    ) -> subprocess.CompletedProcess[str]:
        """Run the platform's script with these words."""
        try:
            return subprocess.run(
                [*TestRunScript.c_Command(checkout, name), *words],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=SCRIPT_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.fixture
    def m_checkout(self, tmp_path: Path) -> Iterator[Path]:
        """A copy whose setup and model check are done, with a stand-in for main.py."""
        checkout = tmp_path / "Audio (copy) R&D"
        try:
            checkout.mkdir()
            for name in SCRIPT_FILES:
                shutil.copy(ROOT / name, checkout / name)
            shutil.copytree(ROOT / "setup_parts", checkout / "setup_parts")
            for tool in ("run_probe", "stop_request"):
                shutil.copytree(ROOT / "tools" / tool, checkout / "tools" / tool)
            builder = checkout / "tools" / "frontend_builder" / "__init__.py"
            builder.parent.mkdir(parents=True)
            builder.write_text(BUILDER, encoding="utf-8")
            page = checkout / "frontend" / "webapp" / "dist" / "index.html"
            page.parent.mkdir(parents=True)  # without it setup asks for Node.js
            page.write_text("", encoding="utf-8")
            (checkout / "main.py").write_text(SERVER, encoding="utf-8")
            fetcher = checkout / "tools" / "model_fetcher" / "__init__.py"
            fetcher.parent.mkdir(parents=True)
            fetcher.write_text("", encoding="utf-8")
            # Setup must not run here: it would install packages.
            stub = checkout / ("setup.ps1" if WINDOWS else "setup.sh")
            body = "throw 'setup was called'\n" if WINDOWS else "#!/bin/sh\nexit 1\n"
            stub.write_text(body, encoding="utf-8", newline="\n")
            subprocess.run(
                [sys.executable, "-m", "venv", "--without-pip", str(checkout / ".venv")],
                timeout=SCRIPT_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=True,
            )
            (checkout / ".run").mkdir()
            # The SHA-256 of no text: this copy has no requirements files.
            empty = "E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855"
            record = f"{empty} requirements-pip.lock requirements.lock\n"
            (checkout / ".run" / "setup.hash").write_text(record, encoding="utf-8")
            yield checkout
        except Exception:
            raise
        finally:
            self.c_Call(checkout, "stop")

    @staticmethod
    def c_FreePort() -> str:
        """A port nobody listens on."""
        try:
            with socket.create_server(("127.0.0.1", 0)) as free:
                return str(free.getsockname()[1])
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_WaitUntilListening(port: str) -> bool:
        """Wait for a server on this port."""
        try:
            deadline = time.monotonic() + SCRIPT_TIMEOUT_S
            while time.monotonic() < deadline:
                try:
                    socket.create_connection(("127.0.0.1", int(port)), 1).close()
                    return True
                except OSError:
                    time.sleep(0.1)
            raise TimeoutError(f"nothing listens on port {port}")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Arguments(checkout: Path) -> list[str]:
        """What the stand-in server got."""
        try:
            return json.loads((checkout / "arguments.json").read_text(encoding="utf-8"))
        except Exception:
            raise
        finally:
            pass

    def test_arguments_reach_the_server_unchanged(self, m_checkout: Path) -> None:
        """Spaces, & and a last backslash survive the start, and the restart that replays them."""
        try:
            port = self.c_FreePort()
            special = "C:\\R&D (new)\\my ^cfg\\" if WINDOWS else "/tmp/R&D *  $HOME/my `cfg`"
            extra = ["--config-dir", special, "--no-persist"]
            done = self.c_Call(m_checkout, "start", "--port", port, *extra)
            assert done.returncode == 0, done.stdout + done.stderr
            assert self.c_Arguments(m_checkout) == ["-w", port, "-hl", *extra]
            (m_checkout / "arguments.json").unlink()
            done = self.c_Call(m_checkout, "restart")
            assert done.returncode == 0, done.stdout + done.stderr
            assert self.c_Arguments(m_checkout) == ["-w", port, "-hl", *extra]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_WaitForBuilds(checkout: Path, count: int) -> list[str]:
        """What the builder noted; the deck comes a moment after the start."""
        try:
            log = checkout / "builder.log"
            deadline = time.monotonic() + SCRIPT_TIMEOUT_S
            while time.monotonic() < deadline:
                lines = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
                if len(lines) >= count:
                    return lines
                time.sleep(0.1)
            raise TimeoutError(f"the builder ran less than {count} times")
        except Exception:
            raise
        finally:
            pass

    def test_the_page_is_checked_first_and_the_deck_afterwards(self, m_checkout: Path) -> None:
        """A page that could not be updated is still used; the deck never delays the app."""
        try:
            (m_checkout / "builder-code").write_text("3", encoding="utf-8")
            done = self.c_Call(m_checkout, "start", "--port", self.c_FreePort())
            assert done.returncode == 0, done.stdout + done.stderr
            wanted = ["webapp before the start", "deck after the start"]
            assert self.c_WaitForBuilds(m_checkout, 2) == wanted
        except Exception:
            raise
        finally:
            pass

    def test_without_a_page_the_app_does_not_start(self, m_checkout: Path) -> None:
        """The error names the setup command that gets Node.js."""
        try:
            (m_checkout / "builder-code").write_text("1", encoding="utf-8")
            done = self.c_Call(m_checkout, "start", "--port", self.c_FreePort())
            assert done.returncode == 1
            output = " ".join((done.stdout + done.stderr).split())
            assert "no web interface to show" in output and "--install" in output
            assert not (m_checkout / "arguments.json").exists()
        except Exception:
            raise
        finally:
            pass

    def test_a_setup_that_chose_docker_starts_nothing_here(self, m_checkout: Path) -> None:
        """Setup ended well, but without an installation in this folder."""
        try:
            shutil.rmtree(m_checkout / ".venv")
            stub = m_checkout / ("setup.ps1" if WINDOWS else "setup.sh")
            stub.write_text("exit 0\n" if WINDOWS else "#!/bin/sh\nexit 0\n", encoding="utf-8")
            stub.chmod(0o755)
            done = self.c_Call(m_checkout, "start", "--port", self.c_FreePort())
            assert done.returncode == 0, done.stdout + done.stderr
            assert "nothing to start here" in " ".join(done.stdout.split())
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(not WINDOWS, reason="cmd.exe starts the server on Windows only")
    @pytest.mark.parametrize("value", ["%TEMP%", 'a"b'])
    def test_what_cmd_would_change_is_refused(self, m_checkout: Path, value: str) -> None:
        """Quotes do not protect these two characters, so the server is not started."""
        try:
            port = self.c_FreePort()
            done = self.c_Call(m_checkout, "start", "--port", port, "--config-dir", value)
            assert done.returncode == 1
            assert "cannot be passed on" in " ".join((done.stdout + done.stderr).split())
            assert not (m_checkout / "arguments.json").exists()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("words", [[], ["abc"], ["0"], ["65536"]])
    def test_a_wrong_port_is_named(self, m_checkout: Path, words: list[str]) -> None:
        """No number from 1 to 65535 after --port: nothing starts."""
        try:
            done = self.c_Call(m_checkout, "start", "--port", *words)
            assert done.returncode == 1
            assert "from 1 to 65535" in " ".join((done.stdout + done.stderr).split())
            assert not (m_checkout / "arguments.json").exists()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(not WINDOWS, reason="only Windows has an old code page for files")
    def test_the_log_takes_every_letter(
        self, m_checkout: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A Cyrillic folder or device name reaches the log as it is."""
        try:
            monkeypatch.delenv("PYTHONIOENCODING", raising=False)
            monkeypatch.delenv("PYTHONUTF8", raising=False)
            server = 'print("\\u041c\\u0438\\u043a")\n' + SERVER
            (m_checkout / "main.py").write_text(server, encoding="utf-8")
            done = self.c_Call(m_checkout, "start", "--port", self.c_FreePort())
            assert done.returncode == 0, done.stdout + done.stderr
            log = (m_checkout / ".run" / "server.log").read_text(encoding="utf-8")
            assert "\u041c\u0438\u043a" in log
        except Exception:
            raise
        finally:
            pass

    def test_stop_ends_a_server_started_by_hand(self, m_checkout: Path) -> None:
        """"python main.py" typed in the folder names no path, and stop still finds it."""
        try:
            port = self.c_FreePort()
            python = "Scripts/python.exe" if WINDOWS else "bin/python"
            server = subprocess.Popen(
                [str(m_checkout / ".venv" / python), "main.py", "-w", port],
                cwd=m_checkout,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            try:
                self.c_WaitUntilListening(port)
                done = self.c_Call(m_checkout, "stop", "--port", port)
                assert done.returncode == 0, done.stdout + done.stderr
                assert "Server stopped" in done.stdout
                server.wait(timeout=SCRIPT_TIMEOUT_S)
            finally:
                server.kill()
        except Exception:
            raise
        finally:
            pass

    def test_stop_leaves_every_other_program_alone(self, m_checkout: Path) -> None:
        """A recorded number that another program has by now, and a tool that has main.py open."""
        others: list[subprocess.Popen[bytes]] = []
        try:
            wait = [sys.executable, "-c", "import time; time.sleep(300)"]
            for words in ([], [str(m_checkout / "main.py")]):
                others.append(
                    subprocess.Popen(
                        [*wait, *words],
                        cwd=m_checkout,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                )
            state, number = m_checkout / ".run", others[0].pid
            (state / "server.pid").write_text(f"{number}\n", encoding="utf-8")
            record = {"pid": number, "port": int(self.c_FreePort()), "test_env": False, "extra": []}
            (state / "server.json").write_text(json.dumps(record), encoding="utf-8")
            done = self.c_Call(m_checkout, "stop")
            assert done.returncode == 0, done.stdout + done.stderr
            assert "not running" in done.stdout
            assert [other.poll() for other in others] == [None, None]
        except Exception:
            raise
        finally:
            for other in others:
                other.kill()
                other.wait(timeout=SCRIPT_TIMEOUT_S)

    def test_restart_keeps_the_flags_after_a_stop_or_a_failure(self, m_checkout: Path) -> None:
        """Losing them would start the normal settings instead of the isolated ones."""
        try:
            port = self.c_FreePort()
            flags = ["--test-env", "--no-persist"]
            assert self.c_Call(m_checkout, "start", "--port", port, *flags).returncode == 0
            assert self.c_Call(m_checkout, "stop").returncode == 0
            assert (m_checkout / "ended.txt").is_file(), "ended by force: nothing was saved"
            record = m_checkout / ".run" / "setup.hash"
            kept = record.read_bytes()
            record.unlink()
            assert self.c_Call(m_checkout, "restart").returncode == 1, "setup fails here"
            record.write_bytes(b"")  # a crash cut the writing off
            assert "Running setup" in self.c_Call(m_checkout, "restart").stdout
            record.write_bytes(kept)
            (m_checkout / "arguments.json").unlink()
            done = self.c_Call(m_checkout, "restart")
            assert done.returncode == 0, done.stdout + done.stderr
            assert self.c_Arguments(m_checkout) == ["-w", port, "-hl", *flags]
            assert "--test-env --no-persist" in self.c_Call(m_checkout, "status").stdout
        except Exception:
            raise
        finally:
            pass

    def test_a_server_that_does_not_end_is_an_error(self, m_checkout: Path) -> None:
        """Otherwise a restart keeps the old code running and reports success."""
        script = m_checkout / ("run.ps1" if WINDOWS else "run.sh")
        normal = script.read_text(encoding="utf-8")
        try:
            port = self.c_FreePort()
            assert self.c_Call(m_checkout, "start", "--port", port).returncode == 0
            # The stand-in for the kill command does nothing.
            if WINDOWS:
                powerless = (
                    normal.replace("taskkill /PID", "rem ")
                    .replace("tools\\stop_request", "tools\\missing")
                    .replace("$StopTimeoutS = 10", "$StopTimeoutS = 1")
                )
            else:
                powerless = normal.replace('kill -s "$sig"', ": ").replace(
                    "STOP_TIMEOUT_S=10 ", "STOP_TIMEOUT_S=1 "
                )
            assert powerless != normal
            script.write_text(powerless, encoding="utf-8", newline="\n")
            done = self.c_Call(m_checkout, "restart")
            assert done.returncode == 1
            assert "server still runs" in " ".join((done.stdout + done.stderr).split())
            assert "Server stopped" not in done.stdout
        except Exception:
            raise
        finally:
            script.write_text(normal, encoding="utf-8", newline="\n")

    def test_logs_follow_shows_both_streams(self, m_checkout: Path) -> None:
        """What the app prints and its errors are in one log, also while following it."""
        try:
            port = self.c_FreePort()
            assert self.c_Call(m_checkout, "logs").returncode == 1, "no log yet"
            assert self.c_Call(m_checkout, "start", "--port", port).returncode == 0
            follower = subprocess.Popen(
                [*self.c_Command(m_checkout), "logs", "--follow"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            limit = threading.Timer(SCRIPT_TIMEOUT_S, follower.kill)
            limit.start()
            try:
                assert follower.stdout is not None
                wanted = {"said on stdout", "said on stderr"}
                for line in follower.stdout:
                    wanted.discard(line.strip())
                    if not wanted:
                        break
                assert not wanted
            finally:
                limit.cancel()
                follower.kill()
                follower.communicate()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_InstalledFiles(checkout: Path) -> list[str]:
        """The lock files that setup installed since the last call."""
        log = checkout / "pip.log"
        try:
            text = log.read_text(encoding="utf-8") if log.is_file() else ""
            return re.findall(r"install .*-r .*(requirements\S*\.lock)", text)
        except Exception:
            raise
        finally:
            log.unlink(missing_ok=True)

    def test_restart_updates_what_setup_installed(self, m_checkout: Path) -> None:
        """The test tools are updated only after --dev, and then by every later setup."""
        try:
            if WINDOWS and not Path(os.environ["WINDIR"], "System32", "msvcp140.dll").is_file():
                pytest.skip("setup would install the Visual C++ runtime")
            script = "setup.ps1" if WINDOWS else "setup.sh"
            shutil.copy(ROOT / script, m_checkout / script)
            (m_checkout / "pip").mkdir()
            (m_checkout / "pip" / "__main__.py").write_text(PIP, encoding="utf-8")
            (m_checkout / "requirements.lock").write_text("a\n", encoding="utf-8")
            tools = m_checkout / "requirements-dev.lock"
            port = self.c_FreePort()
            app = ["requirements-pip.lock", "requirements.lock"]
            steps = (([], app), (["--dev"], [*app, tools.name]))
            for options, expected in steps:
                done = self.c_Call(m_checkout, *options, name="setup")
                assert done.returncode == 0, done.stdout + done.stderr
                assert self.c_InstalledFiles(m_checkout) == expected
                assert self.c_Call(m_checkout, "restart", "--port", port).returncode == 0
                assert self.c_InstalledFiles(m_checkout) == [], "nothing changed"
                tools.write_text(f"b{options}\n", encoding="utf-8")
                assert self.c_Call(m_checkout, "restart").returncode == 0
                assert self.c_InstalledFiles(m_checkout) == (expected if options else [])
                assert self.c_Call(m_checkout, "restart").returncode == 0
                assert self.c_InstalledFiles(m_checkout) == [], "the new state was saved"
        except Exception:
            raise
        finally:
            pass
