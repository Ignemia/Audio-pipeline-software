"""Install or remove support for noise removal on an Intel NPU.

Usage:
    py tools/npu_runtime/__init__.py install | remove
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.npu_runtime.npu_runtime_installer import NpuRuntimeInstaller  # noqa: E402

__all__ = ["NpuRuntimeInstaller"]

if __name__ == "__main__":
    raise SystemExit(NpuRuntimeInstaller.s_Main(sys.argv[1:]))
