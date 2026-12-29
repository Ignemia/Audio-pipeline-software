"""AST/CFG documentation extractor and drift verifier package."""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.docs_extractor.cfg_builder import CfgBuilder  # noqa: E402
from tools.docs_extractor.cfg_graph import CfgGraph  # noqa: E402
from tools.docs_extractor.cfg_scope import CfgScope  # noqa: E402
from tools.docs_extractor.class_edge_builder import ClassEdgeBuilder  # noqa: E402
from tools.docs_extractor.class_record import ClassRecord  # noqa: E402
from tools.docs_extractor.deck_bundle_writer import DeckBundleWriter  # noqa: E402
from tools.docs_extractor.deliverable import Deliverable  # noqa: E402
from tools.docs_extractor.docs_extractor_cli import DocsExtractorCli  # noqa: E402
from tools.docs_extractor.extractor_constants import ExtractorConstants  # noqa: E402
from tools.docs_extractor.file_record import FileRecord  # noqa: E402
from tools.docs_extractor.method_record import MethodRecord  # noqa: E402
from tools.docs_extractor.milestone import Milestone  # noqa: E402
from tools.docs_extractor.module_bundle_builder import ModuleBundleBuilder  # noqa: E402
from tools.docs_extractor.phase import Phase  # noqa: E402
from tools.docs_extractor.plan_data import PlanData  # noqa: E402
from tools.docs_extractor.plan_data_validator import PlanDataValidator  # noqa: E402
from tools.docs_extractor.plan_document_validator import PlanDocumentValidator  # noqa: E402
from tools.docs_extractor.plan_markdown_parser import PlanMarkdownParser  # noqa: E402
from tools.docs_extractor.plan_name_checker import PlanNameChecker  # noqa: E402
from tools.docs_extractor.plan_shape_checker import PlanShapeChecker  # noqa: E402
from tools.docs_extractor.plan_task import PlanTask  # noqa: E402
from tools.docs_extractor.python_ast_scanner import PythonAstScanner  # noqa: E402
from tools.docs_extractor.roadmap_bundle_builder import RoadmapBundleBuilder  # noqa: E402
from tools.docs_extractor.string_interner import StringInterner  # noqa: E402
from tools.docs_extractor.uml_bundle_packer import UmlBundlePacker  # noqa: E402

__all__ = [
    "CfgBuilder",
    "CfgGraph",
    "CfgScope",
    "ClassEdgeBuilder",
    "ClassRecord",
    "DeckBundleWriter",
    "Deliverable",
    "DocsExtractorCli",
    "ExtractorConstants",
    "FileRecord",
    "MethodRecord",
    "Milestone",
    "ModuleBundleBuilder",
    "Phase",
    "PlanData",
    "PlanDataValidator",
    "PlanDocumentValidator",
    "PlanMarkdownParser",
    "PlanNameChecker",
    "PlanShapeChecker",
    "PlanTask",
    "PythonAstScanner",
    "RoadmapBundleBuilder",
    "StringInterner",
    "UmlBundlePacker",
]

if __name__ == "__main__":
    raise SystemExit(DocsExtractorCli.s_Main())
