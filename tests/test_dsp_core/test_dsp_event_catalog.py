"""Unit tests for DspEventCatalog (code -> severity and message template)."""

from src.dsp_core import DspEventCatalog, DspEventCode, DspLogSeverity


class TestDspEventCatalog:
    """T-4003-32: every event code is described and its template formats."""

    def test_every_event_code_has_a_catalog_entry(self) -> None:
        """Each DspEventCode has a severity and a template that formats with both numbers."""
        try:
            for code in DspEventCode:
                severity, template = DspEventCatalog.s_Get(code)
                assert isinstance(severity, DspLogSeverity)
                assert template.format(first_value=1.0, second_value=2.0)
        except Exception:
            raise
        finally:
            pass

    def test_unknown_code_falls_back_to_a_warning(self) -> None:
        """An unregistered integer code still renders as a WARNING."""
        try:
            severity, template = DspEventCatalog.s_Get(9999)
            assert severity == DspLogSeverity.WARNING
            assert "9999" in template.format(first_value=0.0, second_value=0.0, code=9999)
        except Exception:
            raise
        finally:
            pass
