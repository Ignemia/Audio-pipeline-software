"""Unit tests for RuntimeLogDspSink (DSP-library entries follow the RuntimeLog filter)."""

from pathlib import Path

from src.diagnostics import RuntimeLog, RuntimeLogDspSink
from src.dsp_core import DspLog


class TestRuntimeLogDspSink:
    """T-4003-27: filter parity, component and fields kept, stack starts at the caller."""

    @staticmethod
    def c_Text(logs: Path) -> str:
        """Return all log text written so far."""
        try:
            return "".join(p.read_text(encoding="utf-8") for p in sorted(logs.glob("run-*.log*")))
        except Exception:
            return ""
        finally:
            pass

    def test_dsp_entries_follow_runtime_log_filter(self, tmp_path: Path) -> None:
        """INFO skipped without dev, kept with it; errors keep component, fields, traceback."""
        try:
            DspLog.s_InstallSink(RuntimeLogDspSink())
            RuntimeLog.s_Configure(False, tmp_path / "a", flush_interval_s=300.0)
            assert not DspLog.s_Info("quiet info", "gate")
            try:
                raise ValueError("design failed")
            except ValueError as exc:
                assert DspLog.s_Error("HPF design failed", "highpass", exc=exc, q=0.5)
            RuntimeLog.s_Flush()
            text = self.c_Text(tmp_path / "a")
            assert "quiet info" not in text
            assert "HPF design failed" in text and "ValueError: design failed" in text
            assert "DSP" in text and "component='highpass'" in text and "q=0.5" in text
            header = next(ln for ln in text.split("\n") if "HPF design failed" in ln)
            location = header.split(" - ")[0]
            assert "src.dsp_core" not in location and "src.diagnostics" not in location
            assert "test_dsp_entries_follow_runtime_log_filter" in text
            RuntimeLog.s_Shutdown()
            RuntimeLog.s_Configure(True, tmp_path / "b", flush_interval_s=300.0)
            assert DspLog.s_Info("now visible", "gate")
            RuntimeLog.s_Flush()
            assert "now visible" in self.c_Text(tmp_path / "b")
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_InstallSink(None)
