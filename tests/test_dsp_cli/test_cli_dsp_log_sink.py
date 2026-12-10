"""Unit tests for CliDspLogSink (offline runner: stderr for lane B, ring events drained safely)."""

import pytest

from src.dsp_cli import CliDspLogSink
from src.dsp_core import DspEventCode, DspLog, DspLogSeverity


class TestCliDspLogSink:
    """T-4003-35: --verbose prints lane-B entries and SCRATCH_REALLOCATED event lines."""

    def test_cli_prints_lane_b_and_events(self, capsys: pytest.CaptureFixture[str]) -> None:
        """Verbose sink prints a lane-B warning and a drained ring event to stderr."""
        try:
            DspLog.s_GetEventRing().m_drain(100_000)
            sink = CliDspLogSink(verbose=True)
            DspLog.s_InstallSink(sink)
            assert DspLog.s_Warning("filter clamped", "highpass", q=0.2)
            slot = DspLog.s_RegisterComponent("scratch")
            DspLog.s_RtEvent(DspEventCode.SCRATCH_REALLOCATED, slot, 8.0, 32.0)
            assert sink.m_drain_events() == 1
            err = capsys.readouterr().err
            assert "WARNING" in err and "filter clamped" in err and "highpass" in err
            assert "scratch buffer grew 8 -> 32 samples" in err
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)
            DspLog.s_GetEventRing().m_drain(100_000)

    def test_quiet_sink_only_prints_errors_and_above(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Without verbose only ERROR and above print."""
        try:
            sink = CliDspLogSink(verbose=False)
            assert not sink.m_is_enabled(DspLogSeverity.INFO)
            assert not sink.m_is_enabled(DspLogSeverity.WARNING)
            assert sink.m_is_enabled(DspLogSeverity.ERROR)
            DspLog.s_InstallSink(sink)
            assert not DspLog.s_Info("hidden")
            assert DspLog.s_Error("shown", "gate")
            err = capsys.readouterr().err
            assert "hidden" not in err and "shown" in err
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_non_exception_events_do_not_consume_parked_objects(self) -> None:
        """A SCRATCH_REALLOCATED event whose b equals a slot index leaves that object alone."""
        try:
            DspLog.s_GetEventRing().m_drain(100_000)
            sink = CliDspLogSink(verbose=True)
            objects = DspLog.s_GetObjectRing()
            index = objects.m_put(ValueError("still parked"))
            slot = DspLog.s_RegisterComponent("scratch")
            DspLog.s_RtEvent(DspEventCode.SCRATCH_REALLOCATED, slot, 8.0, float(index))
            assert sink.m_drain_events() == 1
            assert isinstance(objects.m_take(index), ValueError)
        except Exception:
            raise
        finally:
            DspLog.s_GetEventRing().m_drain(100_000)
