"""Node.js and npm of this computer."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from tools.frontend_builder.builder_constants import BuilderConstants


class NodeTools:
    """Finds both on PATH and runs commands; an unusable Node.js is an error with a way out."""

    def __init__(self, root: Path) -> None:
        """root is the checkout, whose package file names the needed version."""
        try:
            self.__m_root: Path = root
            on_windows = sys.platform == "win32"
            self.__m_install_command: str = (
                BuilderConstants.WINDOWS_INSTALL_COMMAND
                if on_windows
                else BuilderConstants.UNIX_INSTALL_COMMAND
            )
        except Exception as exc:
            raise RuntimeError(f"No Node.js tools: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_ParseVersion(text: str) -> tuple[int, int]:
        """The first two numbers of a version such as v22.18.0 or >=22.18.0."""
        try:
            match = re.search(r"(\d+)\.(\d+)", text)
            return (int(match[1]), int(match[2])) if match else (0, 0)
        except (TypeError, ValueError):
            return (0, 0)
        finally:
            pass

    def m_find_node(self) -> str:
        """The path of a Node.js that is new enough."""
        try:
            package = json.loads(
                (self.__m_root / BuilderConstants.NODE_VERSION_FILE).read_text(encoding="utf-8")
            )
            needed = self.c_ParseVersion(package["engines"]["node"])
            needed_text = f"{needed[0]}.{needed[1]}"
            node = shutil.which("node")
            found_text = self.__m_ask_version(node) if node else ""
            if not node or not found_text:
                raise RuntimeError(
                    BuilderConstants.MSG_NODE_MISSING.format(
                        needed=needed_text, command=self.__m_install_command
                    )
                )
            if self.c_ParseVersion(found_text) < needed:
                raise RuntimeError(
                    BuilderConstants.MSG_NODE_OLD.format(
                        found=found_text, needed=needed_text, command=self.__m_install_command
                    )
                )
            return node
        except (OSError, ValueError, KeyError) as exc:
            raise RuntimeError(f"The needed Node.js version cannot be read: {exc}") from exc
        finally:
            pass

    def __m_ask_version(self, node: str) -> str:
        """What "node --version" says; nothing when it does not run."""
        try:
            answer = subprocess.run(
                [node, "--version"], capture_output=True, text=True, errors="replace", check=False
            )
            return answer.stdout.strip().lstrip("v") if answer.returncode == 0 else ""
        except OSError:
            return ""
        finally:
            pass

    def m_find_npm(self) -> str:
        """The path of npm."""
        try:
            npm = shutil.which("npm")
            if not npm:
                raise RuntimeError(
                    BuilderConstants.MSG_NPM_MISSING.format(command=self.__m_install_command)
                )
            return npm
        except OSError as exc:
            raise RuntimeError(f"npm cannot be looked up: {exc}") from exc
        finally:
            pass

    def m_run(self, step: str, command: list[str], folder: Path) -> bool:
        """Run a command quietly; when it fails, its last lines are the error."""
        try:
            done = subprocess.run(
                command,
                cwd=folder,
                env={**os.environ, "NO_COLOR": "1"},  # its colour codes are unreadable in a log
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if done.returncode == 0:
                return True
            lines = done.stdout.strip().splitlines()[-BuilderConstants.SHOWN_ERROR_LINES :]
            raise RuntimeError(
                BuilderConstants.MSG_COMMAND_FAILED.format(
                    step=step, code=done.returncode, output="\n".join(lines)
                )
            )
        except OSError as exc:
            raise RuntimeError(f"{step} could not be started: {exc}") from exc
        finally:
            pass
