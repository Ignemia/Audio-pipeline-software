"""CLI runner generating the docs/deck_data/ files or checking the tracked ones."""

import argparse
import sys
from pathlib import Path

from src.common import RepositoryRoot
from tools.docs_extractor.deck_bundle_writer import DeckBundleWriter
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.file_record import FileRecord
from tools.docs_extractor.plan_data import PlanData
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
        repo_root: Path, files: list[FileRecord], plan_data: PlanData
    ) -> int:
        """Generate the bundles in memory and compare the tracked deck data with the roadmap."""
        try:
            writer = DeckBundleWriter(repo_root)
            drifts = writer.m_check_bundles(files, plan_data)
            drifts.extend(writer.m_verify_plan_sync(plan_data))
            plan_check = PlanDataValidator(repo_root).m_validate_all()
            if not plan_check.m_is_ok():
                drifts.extend(plan_check.m_get_data() or [plan_check.m_get_message()])
            if drifts:
                print("Documentation deck drift detected:", file=sys.stderr)
                for line in DocsExtractorCli.c_ReportLines(drifts):
                    print(line, file=sys.stderr)
                return 1
            print("The deck bundles can be generated, and the roadmap and plan data are in sync.")
            return 0
        except Exception as exc:
            raise RuntimeError(f"Deck verification failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_Generate(
        repo_root: Path,
        files: list[FileRecord],
        plan_data: PlanData,
        with_roadmap: bool = True,
    ) -> int:
        """Write the deck data and drop the flowcharts of gone classes.

        Without the roadmap no tracked file is touched: the start of the app builds the deck.
        """
        try:
            writer = DeckBundleWriter(repo_root)
            if with_roadmap:
                writer.m_write_all(files, plan_data)
            else:
                writer.m_write_bundles(files, plan_data)
            removed = writer.m_remove_stale_cfg(files)
            cls_cnt = sum(len(file.m_classes) for file in files)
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
            parser.add_argument(
                "--bundles", action="store_true", help="write only the files that git does not hold"
            )
            args = parser.parse_args(argv)
            repo_root = RepositoryRoot.s_Find()
            files = PythonAstScanner(repo_root).m_scan()
            plan_data = PlanMarkdownParser(repo_root).m_parse_plan()
            if args.verify:
                return DocsExtractorCli.c_Verify(repo_root, files, plan_data)
            return DocsExtractorCli.c_Generate(repo_root, files, plan_data, not args.bundles)
        except SystemExit as exc:
            return exc.code if isinstance(exc.code, int) else 2
        except Exception as exc:
            print(f"docs_extractor failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
