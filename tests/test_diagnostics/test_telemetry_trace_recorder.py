"""Unit tests for TelemetryTraceRecorder (10 Hz JSON-lines trace and recent-packet buffer)."""

import json
import threading
import time
from pathlib import Path

from src.diagnostics import DiagnosticsConstants, ProcessLoadSample, TelemetryTraceRecorder
from tests.support.fake_telemetry_source import FakeTelemetrySource


class TestTelemetryTraceRecorder:
    """T-4003-14: de-duplicated JSON lines, recent buffer with a mark, size cap."""

    def test_10hz_dedupe_and_recent_buffer(self, tmp_path: Path) -> None:
        """Duplicate timestamps are skipped, lines are valid JSON, recent honours the mark."""
        try:
            source = FakeTelemetrySource(fresh=False, start_stamp=1)
            rec = TelemetryTraceRecorder(source, tmp_path, rate_hz=10.0, max_bytes=1_000_000)
            assert rec.m_poll_once(1_000) is True
            assert rec.m_poll_once(2_000) is False
            source.m_stamp = 2
            assert rec.m_poll_once(3_000) is True
            source.m_stamp = 3
            assert rec.m_poll_once(4_000) is True
            trace = rec.m_get_trace_path()
            assert trace is not None and trace.parent == tmp_path
            lines = trace.read_text(encoding="utf-8").strip().split("\n")
            assert len(lines) == 3
            first = json.loads(lines[0])
            assert first["mono_ns"] == 1_000 and "t" in first
            assert first["data"]["output_peak_dbfs"] == -12.0
            recent = rec.m_get_recent_packets(3_000)
            assert [p["mono_ns"] for p in recent] == [3_000, 4_000]
        except Exception:
            raise
        finally:
            pass

    def test_stops_writing_at_size_cap_but_keeps_recent_packets(self, tmp_path: Path) -> None:
        """After max_bytes no more lines are written; the in-memory buffer keeps filling."""
        try:
            source = FakeTelemetrySource(fresh=True)
            rec = TelemetryTraceRecorder(source, tmp_path, rate_hz=10.0, max_bytes=2000)
            for i in range(50):
                rec.m_poll_once(i * 100)
            trace = rec.m_get_trace_path()
            assert trace is not None and trace.stat().st_size <= 2000 + 2000
            written = len(trace.read_text(encoding="utf-8").strip().split("\n"))
            assert 0 < written < 50
            assert len(rec.m_get_recent_packets(0)) == 50
            assert rec.m_is_capped()
        except Exception:
            raise
        finally:
            pass

    def test_thread_start_and_stop(self, tmp_path: Path) -> None:
        """One recorder thread starts, records on its own and records nothing after the stop."""
        rec = TelemetryTraceRecorder(FakeTelemetrySource(fresh=True), tmp_path, rate_hz=200.0)
        try:
            assert rec.m_start() and rec.m_start()
            deadline = time.monotonic() + 10.0
            while len(rec.m_get_recent_packets(0)) < 2 and time.monotonic() < deadline:
                time.sleep(0.005)
            assert len(rec.m_get_recent_packets(0)) >= 2
            names = [thread.name for thread in threading.enumerate()]
            assert names.count(TelemetryTraceRecorder.THREAD_NAME) == 1
            assert rec.m_stop()
            names = [thread.name for thread in threading.enumerate()]
            assert TelemetryTraceRecorder.THREAD_NAME not in names
        except Exception:
            raise
        finally:
            rec.m_stop()

    def test_extra_provider_adds_a_load_block_to_every_line(self, tmp_path: Path) -> None:
        """The optional provider (process load) is stored as 'load' in the trace line."""
        try:
            source = FakeTelemetrySource(fresh=True)
            rec = TelemetryTraceRecorder(
                source, tmp_path, read_load=lambda: ProcessLoadSample(12.5, 3, (4, 1, 0), 1, 0.5, 0)
            )
            assert rec.m_poll_once(1_000)
            trace = rec.m_get_trace_path()
            assert trace is not None
            line = json.loads(trace.read_text(encoding="utf-8").strip())
            assert line["load"]["cpu_pct"] == 12.5 and line["load"]["gc_pauses"] == 1
            assert line["load"]["gc_collections"] == [4, 1, 0]
        except Exception:
            raise
        finally:
            pass

    def test_recent_buffer_covers_the_longest_capture(self, tmp_path: Path) -> None:
        """KD-035: the manifest of a maximum-length capture has telemetry from its first second."""
        try:
            rec = TelemetryTraceRecorder(FakeTelemetrySource(fresh=True), tmp_path)
            step_ns = int(1e9 / DiagnosticsConstants.TRACE_RATE_HZ)
            count = int(
                (DiagnosticsConstants.CAPTURE_MAX_SECONDS + 1.0)
                * DiagnosticsConstants.TRACE_RATE_HZ
            )
            for i in range(count):
                rec.m_poll_once(i * step_ns)
            assert len(rec.m_get_recent_packets(0)) == count
        except Exception:
            raise
        finally:
            pass
