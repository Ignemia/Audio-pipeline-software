"""DocsExtractorCli: what the --verify report says."""

from tools.docs_extractor import DocsExtractorCli, ExtractorConstants


class TestDocsExtractorCli:
    """A long list of drifts is cut off, and the report says by how much."""

    def test_a_cut_report_says_how_many_drifts_are_left(self) -> None:
        """Three drifts above the limit are counted in a last line; a short list has none."""
        try:
            limit = ExtractorConstants.MAX_REPORTED_DRIFTS
            lines = DocsExtractorCli.c_ReportLines([f"file {i}" for i in range(limit + 3)])
            assert len(lines) == limit + 1
            assert lines[-1] == "  ... and 3 more"
            assert DocsExtractorCli.c_ReportLines(["a"]) == ["  - a"]
        except Exception:
            raise
        finally:
            pass
