"""CLI wrapper running FrontendStandardsScanner for npm check:standards."""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.check_frontend_standards.frontend_standards_cli import (  # noqa: E402
    FrontendStandardsCli,
)

__all__ = ["FrontendStandardsCli"]

if __name__ == "__main__":
    raise SystemExit(FrontendStandardsCli.s_Main())
