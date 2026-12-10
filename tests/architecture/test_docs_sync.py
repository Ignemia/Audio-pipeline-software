"""Architecture test verifying docs/deck_data/ matches live Python AST & CFGs."""

from tools.docs_extractor import (
    DeckBundleWriter,
    DeckDataMirror,
    PlanMarkdownParser,
    PythonAstScanner,
)


class TestDocsExtractorSync:
    """Ensures UML, module I/O, and per-method CFG bundles never drift from source."""

    def test_deck_data_ast_and_cfg_bundles_are_in_sync(self) -> None:
        """Verify docs_extractor --verify reports zero out-of-sync bundles."""
        try:
            scanner = PythonAstScanner()
            ast_data = scanner.m_scan()
            writer = DeckBundleWriter()
            drifts = writer.m_verify_ast_sync(ast_data)
            assert drifts == [], (
                "docs/deck_data/ is out of sync; run `py tools/docs_extractor/__init__.py`:\n"
                + "\n".join(drifts[:20])
            )
        except Exception:
            raise
        finally:
            pass

    def test_milestones_and_phases_match_poc_plan(self) -> None:
        """Verify phases.json and milestones.json equal a fresh parse of POC_DEVELOPMENT_PLAN.md."""
        try:
            plan_data = PlanMarkdownParser().m_parse_plan()
            ast_data = PythonAstScanner().m_scan()
            drifts = DeckBundleWriter().m_verify_plan_sync(plan_data, ast_data)
            assert drifts == [], (
                "phases/milestones drifted from the POC plan; run "
                "`py tools/docs_extractor/__init__.py`:\n" + "\n".join(drifts)
            )
        except Exception:
            raise
        finally:
            pass

    def test_deck_copy_matches_deck_data(self) -> None:
        """Verify docs/plans/deck_data is byte-identical to docs/deck_data."""
        try:
            drifts = DeckDataMirror().m_verify()
            assert drifts == [], (
                "docs/plans/deck_data drifted; run `py tools/docs_extractor/__init__.py`:\n"
                + "\n".join(drifts[:20])
            )
        except Exception:
            raise
        finally:
            pass
