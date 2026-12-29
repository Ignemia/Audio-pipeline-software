"""Builds the web interface and the documentation deck, each only when its sources changed.

Usage:
    py tools/frontend_builder/__init__.py            (both)
    py tools/frontend_builder/__init__.py webapp     (frontend/webapp/dist)
    py tools/frontend_builder/__init__.py deck       (docs/plans)

Exit codes: 0 ready, 1 there is no build, 3 the build failed and the earlier one stays in use.
The builder itself needs only the standard library, so that a start of the app waits as short as
possible. A build of the deck also runs tools/docs_extractor, which needs the app's packages.
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.frontend_builder.build_lock import BuildLock  # noqa: E402
from tools.frontend_builder.build_stamp import BuildStamp  # noqa: E402
from tools.frontend_builder.build_target import BuildTarget  # noqa: E402
from tools.frontend_builder.builder_constants import BuilderConstants  # noqa: E402
from tools.frontend_builder.enums import BuildOutcome  # noqa: E402
from tools.frontend_builder.frontend_builder import FrontendBuilder  # noqa: E402
from tools.frontend_builder.frontend_builder_cli import FrontendBuilderCli  # noqa: E402
from tools.frontend_builder.node_tools import NodeTools  # noqa: E402
from tools.frontend_builder.npm_packages import NpmPackages  # noqa: E402
from tools.frontend_builder.output_swap import OutputSwap  # noqa: E402
from tools.frontend_builder.source_fingerprint import SourceFingerprint  # noqa: E402

__all__ = [
    "BuildLock",
    "BuildOutcome",
    "BuildStamp",
    "BuildTarget",
    "BuilderConstants",
    "FrontendBuilder",
    "FrontendBuilderCli",
    "NodeTools",
    "NpmPackages",
    "OutputSwap",
    "SourceFingerprint",
]

if __name__ == "__main__":
    raise SystemExit(FrontendBuilderCli.s_Main(sys.argv[1:]))
