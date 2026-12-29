"""The clean stop of run.ps1 presses Ctrl+Break only in a console of the server alone."""

import json
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TIMEOUT_S = 60

# The real functions of run.ps1 with a made-up process list; prints the ids that would get the key.
ASK = """
$VenvPython = '{python}'; $StopRequest = '{tool}'; $StateFile = '{state}'
{functions}
$start = Get-Date '2026-01-01'
function New-Process([int]$Id, [int]$Parent, [string]$Name, [int]$Second) {{
    return [pscustomobject]@{{
        ProcessId = $Id; ParentProcessId = $Parent; Name = $Name
        CreationDate = $start.AddSeconds($Second)
    }}
}}
$saved = New-Process 4000 1 '{name}' {second}
function Get-CimInstance {{ return $saved }}
$servers = @((New-Process 5000 {parent} 'python.exe' 10), (New-Process 5001 5000 'python.exe' 11))
[void](Send-StopRequest $servers)
"""


@pytest.mark.skipif(sys.platform != "win32", reason="consoles are a matter of Windows")
class TestStopRequest:
    """test_run_script.py checks the other half: a server alone in its console ends cleanly."""

    def test_a_console_with_another_program_gets_no_key(self) -> None:
        """Ctrl+Break would end that program too, for example the terminal of a user."""
        wait = "import time; print('here', flush=True); time.sleep(300)"
        started = f"[sys.executable, '-c', {wait!r}], stdout=sys.stdout"
        outer = f"import subprocess, sys; subprocess.run({started})"
        other = subprocess.Popen(
            [sys.executable, "-c", outer],
            stdout=subprocess.PIPE,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            assert other.stdout is not None
            # The line comes from the second process, so it is in the console too.
            read_line, said = other.stdout.readline, []
            reader = threading.Thread(target=lambda: said.append(read_line()), daemon=True)
            reader.start()
            reader.join(TIMEOUT_S)
            assert said == ["here\n"]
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
            if other.stdout is not None:
                other.stdout.close()

    @pytest.mark.parametrize(
        ("parent", "name", "second", "asked"),
        [
            (4000, "cmd.exe", 9, ["5000", "5001", "4000"]),
            (77, "cmd.exe", 9, ["5000", "5001"]),  # a server started by hand
            (4000, "cmd.exe", 12, ["5000", "5001"]),  # its parent ended, the number was given away
            (4000, "python.exe", 9, ["5000", "5001"]),
        ],
    )
    def test_the_saved_number_counts_only_for_the_parent_of_the_server(
        self, tmp_path: Path, parent: int, name: str, second: int, asked: list[str]
    ) -> None:
        """After a crash of the PC the number may belong to a program of somebody else."""
        try:
            shell = shutil.which("pwsh") or shutil.which("powershell")
            if not shell:
                pytest.skip("no PowerShell")
            script = (ROOT / "run.ps1").read_text(encoding="utf-8")
            functions = re.findall(r"(?ms)^function [\w-]+.*?^}$", script)
            wanted = ("Read-State", "Get-LogWriter", "Send-StopRequest")
            tool, state, given = (tmp_path / part for part in ("tool.py", "state", "given.json"))
            tool.write_text(
                "import json, pathlib, sys\n"
                "target = pathlib.Path(__file__).with_name('given.json')\n"
                "target.write_text(json.dumps(sys.argv[1:]))\n",
                encoding="utf-8",
            )
            state.write_text(json.dumps({"pid": 4000}), encoding="utf-8")
            asking = tmp_path / "ask.ps1"
            asking.write_text(
                ASK.format(
                    python=sys.executable,
                    tool=tool,
                    state=state,
                    functions="\n".join(text for text in functions if text[9:].startswith(wanted)),
                    name=name,
                    second=second,
                    parent=parent,
                ),
                encoding="utf-8",
            )
            done = subprocess.run(
                [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(asking)],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            assert given.is_file(), done.stdout + done.stderr
            assert json.loads(given.read_text(encoding="utf-8")) == asked
        except Exception:
            raise
        finally:
            pass
