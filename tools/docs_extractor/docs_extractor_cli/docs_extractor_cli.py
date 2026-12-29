"""CLI runner generating docs/deck_data/ bundles or verifying AST sync."""

import argparse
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
    def c_Verify(
        repo_root: Path, ast_data: dict[str, object], plan_data: dict[str, object]
    ) -> int:
        """Compare the deck data with the sources and plans; 1 and a report when they differ."""
        try:
            writer = DeckBundleWriter(repo_root)
            drifts = writer.m_verify_ast_sync(ast_data)
            drifts.extend(writer.m_verify_plan_sync(plan_data, ast_data))
            drifts.extend(DeckDataMirror(repo_root).m_verify())
            plan_check = PlanDataValidator(repo_root).m_validate_all()
            if not plan_check.m_is_ok():
                drifts.extend(plan_check.m_get_data() or [plan_check.m_get_message()])
            if drifts:
                print("Documentation deck drift detected:", file=sys.stderr)
                for line in DocsExtractorCli.c_ReportLines(drifts):
                    print(line, file=sys.stderr)
                return 1
            print("Documentation deck AST/CFG bundles and plan data are synchronized.")
            return 0
        except Exception as exc:
            raise RuntimeError(f"Deck verification failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_Generate(
        repo_root: Path, ast_data: dict[str, object], plan_data: dict[str, object]
    ) -> int:
        """Write the deck data, drop the flowcharts of gone classes and refresh the deck copy."""
        try:
            writer = DeckBundleWriter(repo_root)
            writer.m_write_all(ast_data, plan_data)
            removed = writer.m_remove_stale_cfg(ast_data)
            DeckDataMirror(repo_root).m_sync()
            uml = ast_data["uml_bundle"]
            cls_cnt = (
                len(uml["classes"])
                if isinstance(uml, dict) and isinstance(uml.get("classes"), list)
                else 0
            )
            print(
                f"Generated docs/deck_data/ bundles for {cls_cnt} classes; "
                f"removed {removed} stale CFG files."
            )
            return 0
        except Exception as exc:
            raise RuntimeError(f"Deck generation failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Main(argv: list[str] | None = None) -> int:
        """Run generator or --verify check and return POSIX exit status."""
        try:
            parser = argparse.ArgumentParser(
                prog="docs_extractor", description=__doc__, allow_abbrev=False
            )
            parser.add_argument(
                "--verify", action="store_true", help="only compare the deck data, write nothing"
            )
            args = parser.parse_args(argv)
            repo_root = Path(__file__).resolve().parents[3]
            ast_data = PythonAstScanner(repo_root).m_scan()
            plan_data = PlanMarkdownParser(repo_root).m_parse_plan()
            if args.verify:
                return DocsExtractorCli.c_Verify(repo_root, ast_data, plan_data)
            return DocsExtractorCli.c_Generate(repo_root, ast_data, plan_data)
        except SystemExit as exc:
            return exc.code if isinstance(exc.code, int) else 2
        except Exception as exc:
            print(f"docs_extractor failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
