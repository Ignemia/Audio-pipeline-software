"""Unit tests for DspLog lane B (static facade, installed sink, real-time deferral)."""

import threading

from src.dsp_core import DspComponentRegistry, DspEventCode, DspLog, DspLogSeverity
from tests.support.recording_dsp_log_sink import RecordingDspLogSink


class TestDspLog:
    """T-4003-26 / 33: silent without a sink; deferral on the marked real-time thread."""

    def test_no_sink_is_a_silent_noop(self) -> None:
        """Without a sink every lane-B call returns False and raises nothing."""
        try:
            DspLog.s_InstallSink(None)
            assert not DspLog.s_IsEnabled(DspLogSeverity.ERROR)
            assert not DspLog.s_Debug("d")
            assert not DspLog.s_Info("i", "gate")
            assert not DspLog.s_Warning("w", "gate", a=1)
            assert not DspLog.s_Error("e", "gate", exc=ValueError("x"))
            assert not DspLog.s_Critical("c")
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_installed_sink_receives_entries_and_can_be_removed(self) -> None:
        """Installed sink gets severity, component and message with the DspLog frame skip."""
        try:
            sink = RecordingDspLogSink()
            DspLog.s_InstallSink(sink)
            assert DspLog.s_Warning("clamped", "highpass", q=0.2)
            assert sink.m_entries[0][:3] == (DspLogSeverity.WARNING, "highpass", "clamped")
            assert sink.m_entries[0][3] >= 2
            DspLog.s_InstallSink(None)
            assert not DspLog.s_Warning("gone")
            assert len(sink.m_entries) == 1
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_lane_b_on_realtime_thread_is_deferred(self) -> None:
        """A call on the marked real-time thread is parked and delivered by the drain thread."""
        try:
            sink = RecordingDspLogSink()
            DspLog.s_InstallSink(sink)

            def rt_thread() -> None:
                """Mark the current thread as real-time and emit one deferred warning."""
                DspLog.s_MarkRealtimeThread()
                try:
                    DspLog.s_Warning("parked", "gate")
                finally:
                    DspLog.s_UnmarkRealtimeThread()

            worker = threading.Thread(target=rt_thread, name="rt-worker")
            worker.start()
            worker.join(2.0)
            assert sink.m_entries == []
            assert DspLog.s_DrainDeferred() == 1
            severity, component, message, skip, thread_name = sink.m_entries[0]
            assert (severity, component, message) == (DspLogSeverity.WARNING, "gate", "parked")
            assert skip < 0
            assert thread_name != "rt-worker"
            assert DspLog.s_DrainDeferred() == 0
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_deferred_entry_keeps_its_exception_and_fields(self) -> None:
        """Exception and fields of a parked real-time entry reach the sink unchanged."""
        try:
            sink = RecordingDspLogSink()
            DspLog.s_InstallSink(sink)
            error = ValueError("parked detail")

            def rt_thread() -> None:
                """Mark the current thread as real-time and emit one error with details."""
                DspLog.s_MarkRealtimeThread()
                try:
                    DspLog.s_Error("parked", "gate", exc=error, frames=128)
                finally:
                    DspLog.s_UnmarkRealtimeThread()

            worker = threading.Thread(target=rt_thread, name="rt-worker")
            worker.start()
            worker.join(2.0)
            assert sink.m_payloads == []
            assert DspLog.s_DrainDeferred() == 1
            assert sink.m_payloads == [(error, {"frames": 128})]
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_full_deferred_queue_drops_the_oldest_and_counts_it(self) -> None:
        """A full queue keeps the newest DEFERRED_CAPACITY entries and counts the lost ones."""
        try:
            sink = RecordingDspLogSink()
            DspLog.s_InstallSink(sink)
            dropped_before = DspLog.s_GetDeferredDropped()
            extra = 3
            total = DspLog.DEFERRED_CAPACITY + extra

            def rt_thread() -> None:
                """Mark the current thread as real-time and overfill the deferred queue."""
                DspLog.s_MarkRealtimeThread()
                try:
                    for index in range(total):
                        DspLog.s_Warning("parked", "gate", index=index)
                finally:
                    DspLog.s_UnmarkRealtimeThread()

            worker = threading.Thread(target=rt_thread, name="rt-worker")
            worker.start()
            worker.join(2.0)
            assert DspLog.s_GetDeferredDropped() - dropped_before == extra
            assert DspLog.s_DrainDeferred() == DspLog.DEFERRED_CAPACITY
            assert [fields["index"] for _, fields in sink.m_payloads] == list(range(extra, total))
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_clear_only_removes_the_callers_own_mark(self) -> None:
        """Another thread's clear must not wipe the mark of the current real-time thread."""
        try:
            sink = RecordingDspLogSink()
            DspLog.s_InstallSink(sink)
            marked = threading.Event()
            release = threading.Event()

            def rt_thread() -> None:
                """Mark the current thread as real-time, wait, and emit a deferred warning."""
                DspLog.s_MarkRealtimeThread()
                marked.set()
                release.wait(2.0)
                DspLog.s_Warning("still parked", "gate")
                DspLog.s_UnmarkRealtimeThread()

            worker = threading.Thread(target=rt_thread, name="rt-owner")
            worker.start()
            assert marked.wait(2.0)
            DspLog.s_UnmarkRealtimeThread()
            release.set()
            worker.join(2.0)
            assert sink.m_entries == []
            assert DspLog.s_DrainDeferred() == 1
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_installing_a_sink_discards_stale_ring_contents(self) -> None:
        """Events and parked objects left by an earlier run never reach a later sink."""
        try:
            DspLog.s_InstallSink(None)
            assert DspLog.s_RtException(0, ValueError("stale"))
            # The event names the slot that holds the parked exception.
            parked_at = int(DspLog.s_GetEventRing().m_drain(1)[0].m_arg_b)
            assert parked_at >= 0
            DspLog.s_RtEvent(DspEventCode.SCRATCH_REALLOCATED, 0, 1.0, 2.0)
            assert DspLog.s_GetEventRing().m_has_data()
            DspLog.s_InstallSink(RecordingDspLogSink())
            assert not DspLog.s_GetEventRing().m_has_data()
            assert DspLog.s_GetObjectRing().m_take(parked_at) is None
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_component_registry_slots(self) -> None:
        """Components get stable small slots; unknown slots resolve to '?'."""
        try:
            reg = DspComponentRegistry()
            a = reg.m_register("gate")
            b = reg.m_register("limiter")
            assert a != b and a >= 0 and b >= 0
            assert reg.m_register("gate") == a
            assert reg.m_get_name(b) == "limiter"
            assert reg.m_get_name(999) == "?"
        except Exception:
            raise
        finally:
            pass

    def test_fields_named_message_and_component_do_not_collide(self) -> None:
        """Lane-B fields called message/component are accepted; the real arguments win."""
        try:
            sink = RecordingDspLogSink()
            DspLog.s_InstallSink(sink)
            assert DspLog.s_Info("real message", "gate", message="field", component="field")
            assert DspLog.s_Error("boom", "gate", exc=ValueError("x"), message="field")
            assert [e[1:3] for e in sink.m_entries] == [
                ("gate", "real message"),
                ("gate", "boom"),
            ]
            assert sink.m_payloads[0] == (None, {"message": "field", "component": "field"})
            error, fields = sink.m_payloads[1]
            assert isinstance(error, ValueError) and fields == {"message": "field"}
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)
