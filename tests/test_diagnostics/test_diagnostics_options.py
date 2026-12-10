"""Unit tests for DiagnosticsOptions (immutable probe switches)."""

from pathlib import Path

from src.diagnostics import DiagnosticsConstants, DiagnosticsOptions


class TestDiagnosticsOptions:
    """Switch getters and the status dictionary, including the telemetry risk notice."""

    def test_flags_and_status_dict(self) -> None:
        """--telemetry exposes the risk notice in the status dictionary; defaults are off."""
        try:
            off = DiagnosticsOptions(False, False, Path("x"))
            assert not off.m_is_any_enabled()
            assert "telemetry_warning" not in off.m_to_status_dict()
            both = DiagnosticsOptions(True, True, Path("x"))
            assert both.m_is_dev_enabled() and both.m_is_telemetry_enabled()
            assert both.m_get_root_dir() == Path("x")
            status = both.m_to_status_dict()
            assert status["dev"] is True and status["telemetry"] is True
            assert status["telemetry_warning"] == DiagnosticsConstants.TELEMETRY_RISK_NOTICE
        except Exception:
            raise
        finally:
            pass
