"""Install, check or remove the separate Inworld environment (.venv-inworld).

Usage:
    py tools/inworld_runtime/__init__.py install | verify | remove
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.inworld_runtime.inworld_runtime_cli import InworldRuntimeCli  # noqa: E402
from tools.inworld_runtime.inworld_runtime_installer import InworldRuntimeInstaller  # noqa: E402

__all__ = ["InworldRuntimeCli", "InworldRuntimeInstaller"]

if __name__ == "__main__":
    raise SystemExit(InworldRuntimeCli.s_Main(sys.argv[1:]))
