"""Let Windows download one hardware part of Windows ML; the NPU installer runs this last.

A process of its own, because the packages it needs were installed a moment ago.

Usage:
    py tools/npu_runtime/npu_part_installer/__init__.py <part name>
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.npu_runtime.npu_part_installer.npu_part_installer import (  # noqa: E402
    NpuPartInstaller,
)

__all__ = ["NpuPartInstaller"]

if __name__ == "__main__":
    raise SystemExit(NpuPartInstaller.s_Main(sys.argv[1:]))
