"""Architecture rule: no blocking log calls inside m_process / m_process_core call chains."""

from pathlib import Path

from tests.architecture.standards_validator.rt_log_call_scanner import RtLogCallScanner

FIXTURE = """
class Fx:
    def m_process(self, b):
        DspLog.s_Warning("direct")
        return self.m_helper(b)

    def m_helper(self, b):
        RuntimeLog.s_Info("via helper")
        return self.m_deeper(b)

    def m_deeper(self, b):
        DspLog.s_Debug("two levels down")
        return b

    def m_process_core(self, b):
        DspLog.s_RtEvent(1, 2, 3.0, 4.0)
        DspLog.s_RtException(2, ValueError())
        return b

    def m_not_reachable(self, b):
        DspLog.s_Error("control path, fine")
        return b
"""


class TestRtLoggingRule:
    """T-4003-34: scanner flags the fixture and finds nothing in src/."""

    def test_no_blocking_log_calls_in_audio_path(self, tmp_path: Path) -> None:
        """Fixture violations are reported (direct and via self.* helpers); src/ is clean."""
        try:
            fixture = tmp_path / "fixture.py"
            fixture.write_text(FIXTURE, encoding="utf-8")
            found = RtLogCallScanner().m_scan_file(fixture)
            joined = "\n".join(found)
            assert len(found) == 3
            assert "m_process" in joined and "DspLog.s_Warning" in joined
            assert "m_helper" in joined and "RuntimeLog.s_Info" in joined
            assert "m_deeper" in joined and "DspLog.s_Debug" in joined
            assert "s_RtEvent" not in joined and "m_not_reachable" not in joined

            src_root = Path(__file__).resolve().parents[2] / "src"
            violations: list[str] = []
            scanner = RtLogCallScanner()
            for path in sorted(src_root.rglob("*.py")):
                violations.extend(scanner.m_scan_file(path))
            assert violations == []
        except Exception:
            raise
        finally:
            pass
