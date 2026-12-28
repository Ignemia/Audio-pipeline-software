"""CLI runner generating docs/deck_data/ bundles or verifying AST sync."""

import sys
from pathlib import Path

from tools.docs_extractor.deck_bundle_writer import DeckBundleWriter
from tools.docs_extractor.deck_data_mirror import DeckDataMirror
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.plan_data_validator import PlanDataValidator
from tools.docs_extractor.plan_markdown_parser import PlanMarkdownParser
from tools.docs_extractor.python_ast_scanner import PythonAstScanner


class DocsExtractorCli:
    """Orchestrates AST/CFG scanning, plan extraction, writing, and --verify."""

    @staticmethod
    def c_ReportLines(drifts: list[str]) -> list[str]:
        """Return one line per drift up to the limit, then how many more there are."""
        try:
            limit = ExtractorConstants.MAX_REPORTED_DRIFTS
            lines = [f"  - {item}" for item in drifts[:limit]]
            if len(drifts) > limit:
                lines.append(f"  ... and {len(drifts) - limit} more")
            return lines
        except Exception as exc:
            raise RuntimeError(f"Cannot list the drifts: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Main(argv: list[str] | None = None) -> int:
        """Run generator or --verify check and return POSIX exit status."""
        try:
            args = list(argv) if argv is not None else sys.argv[1:]
            verify_only = "--verify" in args
            repo_root = Path(__file__).resolve().parents[3]

            scanner = PythonAstScanner(repo_root)
            ast_data = scanner.m_scan()
            writer = DeckBundleWriter(repo_root)

            parser = PlanMarkdownParser(repo_root)
            plan_data = parser.m_parse_plan()
            mirror = DeckDataMirror(repo_root)

            if verify_only:
                drifts = writer.m_verify_ast_sync(ast_data)
                drifts.extend(writer.m_verify_plan_sync(plan_data, ast_data))
                drifts.extend(mirror.m_verify())
                plan_check = PlanDataValidator(repo_root).m_validate_all()
                drifts.extend(plan_check.m_get_data() or [])
                if not plan_check.m_is_ok():
                    drifts.append(plan_check.m_get_message())
                if drifts:
                    print("Documentation deck drift detected:", file=sys.stderr)
                    for line in DocsExtractorCli.c_ReportLines(drifts):
                        print(line, file=sys.stderr)
                    return 1
                print("Documentation deck AST/CFG bundles and plan data are synchronized.")
                return 0

            writer.m_write_all(ast_data, plan_data)
            mirror.m_sync()
            uml = ast_data["uml_bundle"]
            cls_cnt = (
                len(uml["classes"])
                if isinstance(uml, dict) and isinstance(uml.get("classes"), list)
                else 0
            )
            print(f"Generated docs/deck_data/ bundles for {cls_cnt} classes.")
            return 0
        except Exception as exc:
            print(f"docs_extractor failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
