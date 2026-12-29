"""Unit tests for VadHookBroadcasterService (fan-out, forced release, slow clients)."""

import os
import threading
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from src.api import SseClientRegistry, SsePopOutcome, VadHookBroadcasterService
from src.api.sse_stream_constants import SseStreamConstants
from src.api.vad_hook_constants import VadHookConstants as K
from src.common import WorkerThread
from src.diagnostics import RuntimeLog
from src.dsp_core import VoiceActivityEvent
from tests.support.fake_voice_activity_source import FakeVoiceActivitySource
from tests.support.vad_hook_test_helpers import VadHookTestHelpers as H


class TestVadHookBroadcasterService:
    """T-13003-04..06: identical fan-out, never-sticky release and slow-client isolation."""

    def test_edge_reaches_all_clients_with_same_seq(self) -> None:
        """Two clients receive byte-identical frames for one edge."""
        try:
            src = FakeVoiceActivitySource()
            svc = VadHookBroadcasterService(lambda: [src])
            a = H.s_Open(svc)
            b = H.s_Open(svc)
            H.s_Drain(a)
            H.s_Drain(b)
            src.m_push_edge(True)
            assert svc.m_poll_once() == 1
            fa, fb = H.s_Drain(a), H.s_Drain(b)
            assert fa == fb and len(fa) == 1
            assert H.s_Payloads(fa)[0]["seq"] == 1 and H.s_Payloads(fa)[0]["active"] is True
        except Exception:
            raise
        finally:
            pass

    def test_new_client_gets_snapshot_event_first(self) -> None:
        """A connecting client first receives the current state as event 'snapshot'."""
        try:
            src = FakeVoiceActivitySource()
            src.m_push_edge(True)
            svc = VadHookBroadcasterService(lambda: [src])
            ch = H.s_Open(svc)
            frame = H.s_Drain(ch)[0]
            assert frame.startswith(b"event: snapshot\n")
            assert H.s_Payloads([frame])[0]["nodes"][0]["active"] is True
        except Exception:
            raise
        finally:
            pass

    def test_forced_inactive_on_stop_and_vanished_source(self) -> None:
        """A held key is released on stop and when the source leaves the graph."""
        try:
            src = FakeVoiceActivitySource()
            sources = [src]
            svc = VadHookBroadcasterService(lambda: list(sources))
            ch = H.s_Open(svc)
            H.s_Drain(ch)
            src.m_push_edge(True)
            svc.m_poll_once()
            H.s_Drain(ch)
            sources.clear()
            svc.m_poll_once()
            released = H.s_Payloads(H.s_Drain(ch))
            assert released[-1]["active"] is False and released[-1]["reason"] == "bypass"
            sources.append(src)
            src.m_push_edge(True)
            svc.m_poll_once()
            H.s_Drain(ch)
            assert svc.m_stop() is True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("broken", ["m_consume_vad_events", "m_get_vad_snapshot"])
    def test_a_failing_source_goes_up_and_the_others_work_on(
        self, monkeypatch: pytest.MonkeyPatch, broken: str
    ) -> None:
        """Its key must not stay pressed, and the failure is logged once."""
        try:
            log_error = MagicMock()
            monkeypatch.setattr(RuntimeLog, "s_Error", log_error)
            bad, good = FakeVoiceActivitySource("bad"), FakeVoiceActivitySource("good")
            svc = VadHookBroadcasterService(lambda: [bad, good])
            ch = H.s_Open(svc)
            bad.m_push_edge(True)
            svc.m_poll_once()
            H.s_Drain(ch)
            monkeypatch.setattr(bad, broken, MagicMock(side_effect=RuntimeError("broken")))
            good.m_push_edge(True)
            for _ in range(3):
                svc.m_poll_once()
            sent = [(p["node_id"], p["active"]) for p in H.s_Payloads(H.s_Drain(ch))]
            assert sorted(sent) == [("bad", False), ("good", True)]
            log_error.assert_called_once()
        except Exception:
            raise
        finally:
            pass

    def test_the_hook_looks_rarely_while_nobody_listens(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """500 looks per second are only worth it for a connected push-to-talk tool."""
        try:
            svc = VadHookBroadcasterService(lambda: [])
            waits: list[float] = []

            def note_wait(_worker: WorkerThread, seconds: float) -> bool:
                """Remember the pause; a client comes after the first one, the end after two."""
                waits.append(seconds)
                if len(waits) == 1:
                    H.s_Open(svc)
                else:
                    _worker.m_request_stop()
                return False

            monkeypatch.setattr(WorkerThread, "m_wait_for_stop", note_wait)
            assert svc.m_run_loop()
            assert waits == [K.IDLE_POLL_MS / 1000.0, K.POLL_MS / 1000.0]
        except Exception:
            raise
        finally:
            pass

    def test_hook_sequence_stays_strictly_increasing_after_a_forced_release(self) -> None:
        """A synthetic release uses last+1; the next real edge is renumbered, never reused."""
        try:
            src = FakeVoiceActivitySource()
            sources = [src]
            svc = VadHookBroadcasterService(lambda: list(sources))
            ch = H.s_Open(svc)
            H.s_Drain(ch)
            src.m_push_edge(True)
            svc.m_poll_once()
            sources.clear()
            svc.m_poll_once()
            sources.append(src)
            src.m_push_edge(False)
            svc.m_poll_once()
            seqs = [p["seq"] for p in H.s_Payloads(H.s_Drain(ch))]
            assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs) == 3
        except Exception:
            raise
        finally:
            pass

    def test_stop_delivers_release_to_a_reading_client(self) -> None:
        """The final active:false is queued before the channels are closed."""
        try:
            src = FakeVoiceActivitySource()
            reg = SseClientRegistry(SseStreamConstants.MAX_CLIENTS)
            svc = VadHookBroadcasterService(lambda: [src], registry=reg)
            ch = H.s_Open(svc)
            H.s_Drain(ch)
            src.m_push_edge(True)
            svc.m_poll_once()
            H.s_Drain(ch)
            frames: list[bytes] = []

            def _reader() -> None:
                """Consume frames like the HTTP handler thread does."""
                while True:
                    outcome, frame = ch.m_pop(1.0)
                    if outcome == SsePopOutcome.CLOSED:
                        return
                    if outcome == SsePopOutcome.FRAME:
                        frames.append(frame)

            t = threading.Thread(target=_reader, daemon=True)
            t.start()
            svc.m_stop()
            t.join(2.0)
            assert H.s_Payloads(frames)[-1]["active"] is False
        except Exception:
            raise
        finally:
            pass

    def test_slow_client_does_not_delay_others(self) -> None:
        """A non-reading client drops its own oldest frames; a reading one gets every edge."""
        try:
            src = FakeVoiceActivitySource()
            svc = VadHookBroadcasterService(lambda: [src])
            slow = H.s_Open(svc)
            good = H.s_Open(svc)
            H.s_Drain(good)
            sent = [i % 2 == 0 for i in range(K.CHANNEL_CAPACITY * 3)]
            got: list[bytes] = []
            for active in sent:
                src.m_push_edge(active)
                svc.m_poll_once()
                got.extend(H.s_Drain(good))
            assert [p["active"] for p in H.s_Payloads(got)] == sent
            assert good.m_get_dropped_count() == 0
            assert slow.m_get_dropped_count() > 0
            assert int(str(svc.m_get_status_dict()["dropped"])) > 0
        except Exception:
            raise
        finally:
            pass

    def test_test_event_hold_auto_releases(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """An active test edge stays for hold_ms, then releases itself (never sticks)."""
        try:
            now_s = [100.0]
            monkeypatch.setattr(
                "src.api.vad_hook_broadcaster_service.vad_hook_broadcaster_service.time",
                SimpleNamespace(monotonic=lambda: now_s[0], time_ns=time.time_ns),
            )
            svc = VadHookBroadcasterService(lambda: [])
            ch = H.s_Open(svc)
            H.s_Drain(ch)
            assert svc.m_inject_test_event(True, 60_000).m_is_ok()
            now_s[0] += 59.9
            svc.m_poll_once()
            assert [p["active"] for p in H.s_Payloads(H.s_Drain(ch))] == [True]
            now_s[0] += 0.2
            svc.m_poll_once()
            assert [p["active"] for p in H.s_Payloads(H.s_Drain(ch))] == [False]
        except Exception:
            raise
        finally:
            pass

    def test_client_cap_returns_error(self) -> None:
        """The 9th client is refused with the hook capacity result."""
        try:
            svc = VadHookBroadcasterService(lambda: [])
            for _ in range(SseStreamConstants.MAX_CLIENTS):
                assert svc.m_open_client().m_is_ok()
            assert svc.m_open_client().m_is_err()
            assert svc.m_get_status_dict()["clients"] == SseStreamConstants.MAX_CLIENTS
        except Exception:
            raise
        finally:
            pass

    def test_a_client_that_gets_no_snapshot_keeps_no_place(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A page reconnects by itself: refused clients must not fill the places for the tools."""
        try:
            src = FakeVoiceActivitySource()
            svc = VadHookBroadcasterService(lambda: [src])
            with monkeypatch.context() as broken:
                failure = MagicMock(side_effect=RuntimeError("broken"))
                broken.setattr(src, "m_get_vad_snapshot", failure)
                for _ in range(SseStreamConstants.MAX_CLIENTS + 1):
                    assert svc.m_open_client().m_is_err()
                assert failure.call_count == SseStreamConstants.MAX_CLIENTS + 1
            assert svc.m_get_status_dict()["clients"] == 0
            assert H.s_Drain(H.s_Open(svc))[0].startswith(b"event: snapshot")
        except Exception:
            raise
        finally:
            pass

    def test_connect_snapshot_can_never_arrive_after_a_newer_edge(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A release racing with a connecting client is delivered after the snapshot, not before."""
        try:
            src = FakeVoiceActivitySource()
            src.m_push_edge(True)
            svc = VadHookBroadcasterService(lambda: [src])
            svc.m_poll_once()
            stale = src.m_get_vad_snapshot()
            racers: list[threading.Thread] = []

            def racing_snapshot() -> VoiceActivityEvent:
                """Let another thread broadcast the release while the snapshot is being read."""
                monkeypatch.undo()
                src.m_push_edge(False)
                racers.append(threading.Thread(target=svc.m_poll_once, daemon=True))
                racers[0].start()
                racers[0].join(0.2)
                return stale

            monkeypatch.setattr(src, "m_get_vad_snapshot", racing_snapshot)
            channel = H.s_Open(svc)
            racers[0].join(2.0)
            frames = H.s_Drain(channel)
            assert frames[0].startswith(b"event: snapshot")
            assert H.s_Payloads(frames)[-1]["active"] is False
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_EdgeDelays() -> list[float]:
        """Push 50 edges past the running poll thread; each must arrive, in order."""
        try:
            src = FakeVoiceActivitySource()
            svc = VadHookBroadcasterService(lambda: [src])
            channel = H.s_Open(svc)
            H.s_Drain(channel)
            svc.m_start()
            try:
                delays: list[float] = []
                for i in range(50):
                    start = time.perf_counter()
                    src.m_push_edge(i % 2 == 0)
                    outcome, frame = channel.m_pop(10.0)
                    delays.append(time.perf_counter() - start)
                    assert outcome == SsePopOutcome.FRAME
                    assert H.s_Payloads([frame])[0]["active"] is (i % 2 == 0)
                return delays
            finally:
                svc.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_running_poll_thread_delivers_every_edge(self) -> None:
        """No edge is lost or reordered between the source and the client queue."""
        try:
            assert len(self.c_EdgeDelays()) == 50
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(
        os.environ.get("RA_SPEED_CHECK") != "1",
        reason="needs an idle computer and RA_SPEED_CHECK=1",
    )
    def test_edge_reaches_the_client_queue_within_20_ms(self) -> None:
        """Median edge-to-queue delay of the running 2 ms poll thread (plan budget 20 ms)."""
        try:
            delays = self.c_EdgeDelays()
            assert sorted(delays)[len(delays) // 2] < 0.020
        except Exception:
            raise
        finally:
            pass

    def test_snapshot_continues_the_sequence_and_lists_released_nodes(self) -> None:
        """KD-054: a reconnecting client never sees an older number or misses a release."""
        try:
            src = FakeVoiceActivitySource()
            sources = [src]
            svc = VadHookBroadcasterService(lambda: list(sources))
            ch = H.s_Open(svc)
            H.s_Drain(ch)
            src.m_push_edge(True)
            svc.m_poll_once()
            sources.clear()
            svc.m_poll_once()
            last = H.s_Payloads(H.s_Drain(ch))[-1]["seq"]
            gone = H.s_Payloads(H.s_Drain(H.s_Open(svc)))[0]["nodes"]
            assert [(n["node_id"], n["active"], n["seq"]) for n in gone] == [
                (src.m_node_id, False, last)
            ]
            sources.append(src)
            src.m_push_edge(False)
            svc.m_poll_once()
            last = H.s_Payloads(H.s_Drain(ch))[-1]["seq"]
            assert src.m_get_vad_snapshot().m_seq < last
            back = H.s_Open(svc)
            assert H.s_Payloads(H.s_Drain(back))[0]["nodes"][0]["seq"] == last
            src.m_push_edge(True)
            waiting = H.s_Open(svc)  # the new edge is in the state but not sent yet
            first = H.s_Payloads(H.s_Drain(waiting))[0]["nodes"][0]
            svc.m_poll_once()
            assert first["seq"] < H.s_Payloads(H.s_Drain(waiting))[-1]["seq"]
        except Exception:
            raise
        finally:
            pass
