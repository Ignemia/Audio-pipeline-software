"""AST/CFG documentation extractor and drift verifier package."""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.docs_extractor.cfg_builder import CfgBuilder  # noqa: E402
from tools.docs_extractor.cfg_graph import CfgGraph  # noqa: E402
from tools.docs_extractor.cfg_scope import CfgScope  # noqa: E402
from tools.docs_extractor.deck_bundle_writer import DeckBundleWriter  # noqa: E402
from tools.docs_extractor.deck_data_mirror import DeckDataMirror  # noqa: E402
from tools.docs_extractor.docs_extractor_cli import DocsExtractorCli  # noqa: E402
from tools.docs_extractor.extractor_constants import ExtractorConstants  # noqa: E402
from tools.docs_extractor.plan_data_validator import PlanDataValidator  # noqa: E402
from tools.docs_extractor.plan_markdown_parser import PlanMarkdownParser  # noqa: E402
from tools.docs_extractor.plan_shape_checker import PlanShapeChecker  # noqa: E402
from tools.docs_extractor.python_ast_scanner import PythonAstScanner  # noqa: E402
from tools.docs_extractor.string_interner import StringInterner  # noqa: E402

__all__ = [
    "CfgBuilder",
    "CfgGraph",
    "CfgScope",
    "DeckBundleWriter",
    "DeckDataMirror",
    "DocsExtractorCli",
    "ExtractorConstants",
    "PlanDataValidator",
    "PlanMarkdownParser",
    "PlanShapeChecker",
    "PythonAstScanner",
    "StringInterner",
]

if __name__ == "__main__":
    raise SystemExit(DocsExtractorCli.s_Main())
