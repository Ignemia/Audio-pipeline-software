"""Renew the lock files: the exact versions and checksums that setup, Docker and CI install.

Usage:
    py tools/lock_renewer/__init__.py              (after a change in a requirements*.txt)
    py tools/lock_renewer/__init__.py --upgrade    (take the newest versions the ranges allow)
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.lock_renewer.lock_renewer import LockRenewer  # noqa: E402

__all__ = ["LockRenewer"]

if __name__ == "__main__":
    raise SystemExit(LockRenewer.s_Main(sys.argv[1:]))
