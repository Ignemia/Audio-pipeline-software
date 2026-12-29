"""DocsExtractorCli: its options, and what the --verify report says."""

import pytest

from tools.docs_extractor import DocsExtractorCli, ExtractorConstants, PythonAstScanner


class TestDocsExtractorCli:
    """A wrong option writes nothing, and a cut report says by how much it is cut."""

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

    def test_a_misspelt_option_does_not_start_the_generator(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """'--verfiy' fails and '--help' ends well; neither writes the deck."""
        try:
            written: list[object] = []
            monkeypatch.setattr(DocsExtractorCli, "c_Generate", lambda *args: written.append(args))
            assert DocsExtractorCli.s_Main(["--verfiy"]) == 2
            assert DocsExtractorCli.s_Main(["--help"]) == 0
            assert written == []
        except Exception:
            raise
        finally:
            pass

    def test_an_empty_scan_makes_verify_fail(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A scan that finds nothing is a broken scan, not a deck in sync."""
        try:
            monkeypatch.setattr(PythonAstScanner, "m_scan", lambda _scanner: [])
            assert DocsExtractorCli.s_Main(["--verify"]) == 1
            assert "The scan found no source file" in capsys.readouterr().err
        except Exception:
            raise
        finally:
            pass
