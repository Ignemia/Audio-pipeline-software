"""Write each lock file from its requirements file, with every version and checksum."""

import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from src.common import RepositoryRoot, VisibleCommandRunner
from src.dsp_inference import InferenceConstants


class LockRenewer:
    """uv resolves for Windows, Linux and macOS at once; it lives in a throwaway environment."""

    UV_REQUIREMENT: str = "uv==0.13.10"
    OLDEST_PYTHON: str = "3.12"
    UPGRADE_FLAG: str = "--upgrade"
    RENEW_COMMAND: str = "python tools/lock_renewer/__init__.py"
    USAGE: str = "Usage: python tools/lock_renewer/__init__.py [--upgrade]"
    # (lock file, its requirements file, the lock whose versions it must share); in this order.
    LOCKS: tuple[tuple[str, str, str], ...] = (
        ("requirements-pip.lock", "requirements-pip.txt", ""),
        ("requirements.lock", "requirements.txt", ""),
        ("requirements-dev.lock", "requirements-dev.txt", "requirements.lock"),
        ("requirements-npu.lock", "requirements-npu.txt", "requirements.lock"),
        ("requirements-mlx.lock", "requirements-mlx.txt", "requirements.lock"),
        ("requirements-torch.lock", "requirements-torch.txt", "requirements.lock"),
        (InferenceConstants.INWORLD_LOCK_FILE, "requirements-inworld.txt", ""),
    )
    # torch with CUDA exists only in PyTorch's own index; the other packages come from PyPI.
    INDEX_OPTIONS: dict[str, tuple[str, ...]] = {
        InferenceConstants.INWORLD_LOCK_FILE: (
            "--extra-index-url",
            InferenceConstants.INWORLD_TORCH_INDEX,
            "--index-strategy",
            "unsafe-best-match",
        )
    }

    def __init__(
        self, run_command: Callable[[list[str]], int] | None = None, root: Path | None = None
    ) -> None:
        """run_command and root are replaced in tests."""
        try:
            self.__m_run: Callable[[list[str]], int] = run_command or VisibleCommandRunner.s_Run
            self.__m_root: Path = root or RepositoryRoot.s_Find()
        except Exception as exc:
            raise RuntimeError("Failed to initialize LockRenewer") from exc
        finally:
            pass

    def m_get_steps(self, environment: Path, upgrade: bool) -> list[list[str]]:
        """Return the commands in order; environment is the throwaway folder for uv."""
        try:
            folder = "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
            python = str(environment / folder)
            steps = [
                [sys.executable, "-m", "venv", str(environment)],
                [python, "-m", "pip", "install", "-q", self.UV_REQUIREMENT],
            ]
            for lock, source, shared in self.LOCKS:
                command = [
                    python,
                    "-m",
                    "uv",
                    "pip",
                    "compile",
                    str(self.__m_root / source),
                    "--output-file",
                    str(self.__m_root / lock),
                    "--universal",
                    "--python-version",
                    self.OLDEST_PYTHON,
                    "--generate-hashes",
                    "--no-annotate",
                    "--custom-compile-command",
                    self.RENEW_COMMAND,
                    "--quiet",
                ]
                command += self.INDEX_OPTIONS.get(lock, ())
                if shared:
                    command += ["--constraint", str(self.__m_root / shared)]
                if upgrade:
                    command.append(self.UPGRADE_FLAG)
                steps.append(command)
            return steps
        except Exception:
            return []
        finally:
            pass

    def m_renew(self, upgrade: bool) -> bool:
        """Run every step; False as soon as one fails. Versions stay unless upgrade asks."""
        try:
            with tempfile.TemporaryDirectory() as folder:
                steps = self.m_get_steps(Path(folder), upgrade)
                return bool(steps) and all(self.__m_run(command) == 0 for command in steps)
        except Exception as exc:
            print(f"The lock files were not renewed: {exc}", file=sys.stderr)
            return False
        finally:
            pass

    @staticmethod
    def s_Main(argv: list[str]) -> int:
        """CLI entry point."""
        try:
            if argv not in ([], [LockRenewer.UPGRADE_FLAG]):
                print(LockRenewer.USAGE, file=sys.stderr)
                return 2
            return 0 if LockRenewer().m_renew(bool(argv)) else 1
        except Exception as exc:
            print(f"The lock files were not renewed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
