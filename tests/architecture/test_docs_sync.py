"""Architecture test verifying docs/deck_data/ matches live Python AST & CFGs."""

from tools.docs_extractor import DeckBundleWriter, PythonAstScanner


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
