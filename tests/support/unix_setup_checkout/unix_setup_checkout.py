"""A checkout for setup.sh on a made-up computer: every program on its PATH is a stand-in."""

import os
import select
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SETUP_TIMEOUT_S = 90

# The real programs that the scripts may use.
BASICS = (
    *("sh", "sed", "grep", "awk", "head", "tail", "tr", "cut", "wc", "sort", "cat"),
    *("rm", "cp", "mkdir", "chown", "chmod", "dirname", "readlink", "env", "printf"),
)

# Every stand-in notes its call with the user it runs as: root or user.
NOTE = """[ "$FAKE_UID" = 0 ] && who=root || who=user
printf '%s\\n' "$who: {name} $*" >> "$FAKE_LOG"
"""
STAND_INS = {
    "id": '[ $# -eq 1 ] && echo "$FAKE_UID" || echo 1000\n',
    "uname": 'case "$1" in -r) echo "$FAKE_KERNEL" ;; -m) echo "$FAKE_MACHINE" ;; '
    '*) echo "$FAKE_SYSTEM" ;; esac\n',
    # sudo -u <user> [-H] <command>: goes on as that user, as the real one does
    "sudo": NOTE + 'shift 2; [ "$1" = -H ] && shift\nFAKE_UID=1000 SUDO_USER=root exec "$@"\n',
}
# Setup ends when this Python is asked for a .venv.
PYTHON = (
    NOTE
    + """case "$2" in
    venv) exit 1 ;;
    *find_library*) [ -e "$FAKE_LIBRARY" ] ;;
    *) echo {version} ;;
esac
"""
)

# How each package manager says which version it has; "$version" is empty for an unknown package.
VERSION_ANSWERS = {
    "apt-cache": 'printf "$2:\\n  Installed: (none)\\n  Candidate: ${version:-(none)}\\n"',
    "dnf": 'echo "$version"',
    "pacman": 'printf "Name            : x\\n${version:+Version         : 1:$version-1}\\n"',
    "zypper": 'printf "Name           : x\\n${version:+Version        : $version-1.1}\\n"',
    "apk": 'printf "$2 policy:\\n  1.2.3-r0:\\n    https://old\\n${version:+  $version-r1:}\\n"',
    "brew": 'printf "${version:+==> x: stable $version (bottled), HEAD}\\nmore\\n"',
}
# An installation makes the programs that the packages bring.
MANAGER = (
    NOTE
    + """
for package in "$@"; do :; done
case "$*" in
    *policy*|*repoquery*|*-Si*|*info*)
        version=$(sed -n "s/^$package //p" "$FAKE_VERSIONS")
        {answer} ;;
    *update*) ;;
    *) for package in "$@"; do
           case "$package" in
               python*venv) ;;
               python*) cp "$FAKE_LATER/python3" "$FAKE_TOOLS/python3" ;;
               node*) cp "$FAKE_LATER/node" "$FAKE_LATER/npm" "$FAKE_TOOLS/" ;;
               *portaudio*) : > "$FAKE_LIBRARY" ;;
           esac
       done ;;
esac
"""
)


class UnixSetupCheckout:
    """Runs the real setup.sh in it, with or without somebody at a terminal."""

    def __init__(self, root: Path) -> None:
        """Copy the scripts into root and make the stand-ins."""
        try:
            self.m_root: Path = root / "Audio (copy) R&D"
            self.m_tools: Path = root / "tools"
            self.m_later: Path = root / "later"
            self.__m_log: Path = root / "calls.log"
            for folder in (self.m_root, self.m_tools, self.m_later):
                folder.mkdir(parents=True)
            for name in ("setup.sh", "requirements_hash.sh"):
                shutil.copy(ROOT / name, self.m_root / name)
            shutil.copytree(ROOT / "setup_parts", self.m_root / "setup_parts")
            # Scripts, not links: writing a stand-in over a link would replace the real program.
            for name in BASICS:
                if real := shutil.which(name):
                    self.m_add_tool(name, f'exec "{real}" "$@"\n')
            for name, body in STAND_INS.items():
                self.m_add_tool(name, body)
            self.m_add_tool("python3", PYTHON.replace("{version}", "3.13"), self.m_later)
            self.m_add_tool("node", "echo v24.1.0\n", self.m_later)
            self.m_add_tool("npm", "", self.m_later)
            self.m_versions: Path = root / "versions"
            self.m_versions.write_text("", encoding="utf-8")
            self.m_environment: dict[str, str] = {
                "PATH": str(self.m_tools),
                "HOME": str(root),
                "FAKE_UID": "1000",
                "FAKE_SYSTEM": "Linux",
                "FAKE_KERNEL": "6.8.0-generic",
                "FAKE_MACHINE": "x86_64",
                "FAKE_LOG": str(self.__m_log),
                "FAKE_TOOLS": str(self.m_tools),
                "FAKE_LATER": str(self.m_later),
                "FAKE_LIBRARY": str(root / "libportaudio"),
                "FAKE_VERSIONS": str(self.m_versions),
            }
        except Exception as exc:
            raise RuntimeError(f"No test checkout: {exc}") from exc
        finally:
            pass

    def m_add_tool(self, name: str, body: str, folder: Path | None = None) -> bool:
        """Put a shell script of this name on PATH, or into another folder."""
        try:
            path = (folder or self.m_tools) / name
            if path.is_symlink():
                raise RuntimeError(f"{path} is a link; the stand-in would replace its target")
            text = body.replace("{name}", name)
            path.write_text(f"#!/bin/sh\n{text}", encoding="utf-8", newline="\n")
            path.chmod(0o755)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_add_python(self, version: str) -> bool:
        """An installed Python of this version."""
        try:
            return self.m_add_tool("python3", PYTHON.replace("{version}", version))
        except Exception:
            raise
        finally:
            pass

    def m_add_manager(self, manager: str, system: str, versions: dict[str, str]) -> bool:
        """A package manager that offers these packages, on a system of this name."""
        try:
            asking = "apt-cache" if manager == "apt-get" else manager
            for name in {manager, asking}:
                body = MANAGER.replace("{answer}", VERSION_ANSWERS[asking])
                self.m_add_tool(name, body)
            lines = [f"{package} {version}\n" for package, version in versions.items()]
            self.m_versions.write_text("".join(lines), encoding="utf-8")
            release = self.m_root.parent / "os-release"
            release.write_text(f'ID=x\nPRETTY_NAME="{system}"\n', encoding="utf-8")
            return self.m_append("setup_paths.sh", f'OS_RELEASE_FILE="{release}"\n')
        except Exception:
            raise
        finally:
            pass

    def m_append(self, part: str, text: str) -> bool:
        """Change a value of one of the sourced scripts."""
        try:
            with (self.m_root / "setup_parts" / part).open("a", encoding="utf-8") as script:
                script.write(text)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_as_sudo(self) -> bool:
        """The next runs are started by "sudo" of the user max."""
        try:
            self.m_environment.update({"FAKE_UID": "0", "SUDO_USER": "max"})
            return True
        except Exception:
            raise
        finally:
            pass

    def m_setup(self, *options: str, answers: str | None = None) -> tuple[int, str]:
        """Run setup; with answers it runs in a terminal, where somebody types them."""
        try:
            command = ["/bin/sh", str(self.m_root / "setup.sh"), *options]
            if answers is None:
                done = subprocess.run(
                    command,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    env=self.m_environment,
                    timeout=SETUP_TIMEOUT_S,
                    check=False,
                )
                return done.returncode, " ".join((done.stdout + done.stderr).split())
            return self.__m_run_in_terminal(command, answers)
        except Exception:
            raise
        finally:
            pass

    def __m_run_in_terminal(self, command: list[str], answers: str) -> tuple[int, str]:
        """The same with a real pseudo terminal as input and output.

        Raises TimeoutError with the output so far when setup still waits for an answer.
        """
        try:
            if sys.platform != "win32":  # it has no pseudo terminals
                outer, inner = os.openpty()
                running = subprocess.Popen(
                    command, stdin=inner, stdout=inner, stderr=inner, env=self.m_environment
                )
                os.close(inner)
                os.write(outer, answers.encode())
                deadline = time.monotonic() + SETUP_TIMEOUT_S
                output = " ".join(self.c_ReadAll(outer, deadline).decode(errors="replace").split())
                if time.monotonic() >= deadline:
                    running.kill()
                    running.wait()
                    raise TimeoutError(f"setup did not end in {SETUP_TIMEOUT_S} s: {output}")
                return running.wait(timeout=SETUP_TIMEOUT_S), output
            raise RuntimeError("setup.sh is not for Windows")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ReadAll(terminal: int, deadline: float) -> bytes:
        """Everything the program prints until it ends or the deadline has passed."""
        pieces: list[bytes] = []
        try:
            while (left_s := deadline - time.monotonic()) > 0:
                if select.select([terminal], [], [], left_s)[0]:
                    piece = os.read(terminal, 4096)
                    if not piece:
                        break
                    pieces.append(piece)
            return b"".join(pieces)
        except OSError:
            return b"".join(pieces)  # Linux reports the end of the other side as an error
        finally:
            os.close(terminal)

    def m_get_calls(self, *names: str) -> list[str]:
        """All calls of these stand-ins so far, each with its user."""
        try:
            lines = self.__m_log.read_text().splitlines() if self.__m_log.is_file() else []
            return [line for line in lines if line.split()[1] in names]
        except Exception:
            raise
        finally:
            pass
