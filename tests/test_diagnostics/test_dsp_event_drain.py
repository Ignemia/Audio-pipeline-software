"""Unit tests for DspEventDrain (ring events become rate-limited runtime log entries)."""

import threading
import time
from pathlib import Path

import numpy as np
import pytest

from src.diagnostics import DspEventDrain, RuntimeLog, RuntimeLogTailReader
from src.dsp_core import DspEventCode, DspEventRing, DspLog
from tests.support.failing_node import FailingNode
from tests.support.recording_dsp_log_sink import RecordingDspLogSink


class TestDspEventDrain:
    """T-4003-30 / 31: full node tracebacks reach the log; floods are limited with a summary."""

    @staticmethod
    def c_Text(logs: Path) -> str:
        """Return all log text written so far."""
        try:
            return "".join(p.read_text(encoding="utf-8") for p in sorted(logs.glob("run-*.log*")))
        except Exception:
            return ""
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_node_exception_reaches_log_with_full_traceback(self, tmp_path: Path) -> None:
        """A raising node yields an ERROR with its traceback, then a breaker-trip entry."""
        try:
            DspLog.s_GetEventRing().m_drain(100_000)
            RuntimeLog.s_Configure(False, tmp_path / "logs", flush_interval_s=300.0)
            drain = DspEventDrain()
            node = FailingNode("gate", "node exploded")
            block = np.zeros(32, dtype=np.float32)
            node.m_process(block)
            assert drain.m_drain_once() >= 1
            RuntimeLog.s_Flush()
            text = self.c_Text(tmp_path / "logs")
            assert "ERROR" in text and "gate" in text
            assert "exception in m_process" in text
            assert "RuntimeError: node exploded" in text
            assert "m_process_core" in text and "failing_node.py" in text
            for _ in range(10):
                node.m_process(block)
            drain.m_drain_once()
            RuntimeLog.s_Flush()
            assert "circuit breaker tripped" in self.c_Text(tmp_path / "logs")
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_rate_limit_and_suppressed_summary(self, tmp_path: Path) -> None:
        """10 000 identical events in one second give 10 entries plus one summary, then one more."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(100_000)
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            drain = DspEventDrain(max_per_second=10)
            slot = DspLog.s_RegisterComponent("flood")
            code = int(DspEventCode.SCRATCH_REALLOCATED)
            base = 1_000_000_000_000
            for batch in range(5):
                for i in range(2000):
                    t_ns = base + (batch * 2000 + i) * 90_000
                    ring.m_push(code, slot, 1.0, 2.0, t_ns)
                drain.m_drain_once(now_ns=base + 900_000_000)
            ring.m_push(code, slot, 1.0, 2.0, base + 2_000_000_000)
            drain.m_drain_once(now_ns=base + 2_100_000_000)
            RuntimeLog.s_Flush()
            lines = [
                ln
                for ln in self.c_Text(tmp_path / "logs").split("\n")
                if "flood" in ln and ln and not ln.startswith(" ")
            ]
            summaries = [ln for ln in lines if "suppressed" in ln]
            plain = [ln for ln in lines if "suppressed" not in ln]
            assert len(summaries) == 1 and "9990" in summaries[0]
            assert len(plain) == 11
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_GetEventRing().m_drain(100_000)

    def test_an_exception_is_logged_with_its_own_event_only(self, tmp_path: Path) -> None:
        """The event that carries no exception gets none; the one that does shows it once."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(100_000)
            RuntimeLog.s_Configure(False, tmp_path / "logs", flush_interval_s=300.0)
            slot = DspLog.s_RegisterComponent("keeper")
            ring.m_push(int(DspEventCode.NODE_TRIPPED), slot, 8.0, 0.0, 1_000)
            error = RuntimeError("keep me")
            ring.m_push(int(DspEventCode.NODE_EXCEPTION), slot, 1.0, 0.0, 2_000, error)
            DspEventDrain().m_drain_once(now_ns=3_000)
            RuntimeLog.s_Flush()
            text = self.c_Text(tmp_path / "logs")
            assert "circuit breaker tripped" in text
            assert text.count("RuntimeError: keep me") == 1
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_GetEventRing().m_drain(100_000)

    def test_entries_lost_by_the_deferred_queue_are_reported(self, tmp_path: Path) -> None:
        """A log call of the audio thread that found no room shows up in the loss warning."""
        try:
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            DspLog.s_InstallSink(RecordingDspLogSink())
            drain = DspEventDrain()
            drain.m_drain_once()
            RuntimeLog.s_Flush()
            earlier = len(self.c_Text(tmp_path / "logs"))

            def overfill() -> None:
                """Park three entries more than the queue holds, as the audio thread."""
                DspLog.s_MarkRealtimeThread()
                try:
                    for _ in range(DspLog.DEFERRED_CAPACITY + 3):
                        DspLog.s_Warning("parked", "gate")
                finally:
                    DspLog.s_UnmarkRealtimeThread()

            worker_thread = threading.Thread(target=overfill)
            worker_thread.start()
            worker_thread.join(10.0)
            drain.m_drain_once()
            RuntimeLog.s_Flush()
            assert "DSP logging dropped 3 event(s)" in self.c_Text(tmp_path / "logs")[earlier:]
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)
            RuntimeLog.s_Shutdown()

    def test_events_lost_in_a_full_ring_are_reported_once(self, tmp_path: Path) -> None:
        """More events than the ring holds: the loss is named once, with its size."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(100_000)
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            drain = DspEventDrain()
            drain.m_drain_once()
            RuntimeLog.s_Flush()
            earlier = len(self.c_Text(tmp_path / "logs"))
            slot = DspLog.s_RegisterComponent("full")
            for index in range(DspEventRing.DEFAULT_CAPACITY + 5):
                ring.m_push(int(DspEventCode.SCRATCH_REALLOCATED), slot, 1.0, 2.0, 1_000 + index)
            drain.m_drain_once(now_ns=1_000_000)
            drain.m_drain_once(now_ns=2_000_000)
            RuntimeLog.s_Flush()
            text = self.c_Text(tmp_path / "logs")[earlier:]
            assert text.count("DSP logging dropped") == 1
            assert "DSP logging dropped 5 event(s)" in text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_GetEventRing().m_drain(100_000)

    def test_concurrent_drains_never_duplicate_events(self, tmp_path: Path) -> None:
        """Several threads draining at once write every event exactly once."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(100_000)
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            drain = DspEventDrain(max_per_second=100_000)
            slot = DspLog.s_RegisterComponent("racer")
            for i in range(400):
                ring.m_push(int(DspEventCode.SCRATCH_REALLOCATED), slot, 1.0, 2.0, 1_000 + i)
            totals: list[int] = []

            def worker() -> None:
                """Drain the event ring repeatedly and record how many events were consumed."""
                total = 0
                for _ in range(50):
                    total += drain.m_drain_once(now_ns=2_000)
                totals.append(total)

            threads = [threading.Thread(target=worker) for _ in range(4)]
            for worker_thread in threads:
                worker_thread.start()
            for worker_thread in threads:
                worker_thread.join(10.0)
            assert sum(totals) == 400
            RuntimeLog.s_Flush()
            lines = self.c_Text(tmp_path / "logs").splitlines()
            assert sum("scratch buffer grew" in line for line in lines) == 400
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_GetEventRing().m_drain(100_000)

    def test_drained_events_keep_the_time_they_happened(self, tmp_path: Path) -> None:
        """An event pushed 5 s ago is logged 5 s in the past, not at the drain time."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(100_000)
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            slot = DspLog.s_RegisterComponent("stamped")
            before_ns = time.time_ns()
            happened = time.perf_counter_ns() - 5_000_000_000
            ring.m_push(int(DspEventCode.GATE_OPENED), slot, -20.0, -30.0, happened)
            assert DspEventDrain().m_drain_once() == 1
            RuntimeLog.s_Flush()
            after_ns = time.time_ns()
            line = next(ln for ln in self.c_Text(tmp_path / "logs").split("\n") if "stamped" in ln)
            logged_ns = RuntimeLogTailReader.c_ParseTimestampNs(
                line.split(" ")[0] + " " + line.split(" ")[1]
            )
            slack_ns = 50_000_000  # the log keeps milliseconds; the wall clock ticks coarsely
            earliest_ns = before_ns - 5_000_000_000 - slack_ns
            assert earliest_ns <= logged_ns <= after_ns - 5_000_000_000 + slack_ns
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_GetEventRing().m_drain(100_000)
