"""Tests for the spectrum stream: client-driven lifecycle, races, faults and the live route."""

import http.client
import json
import threading
import time
from collections.abc import Callable

import pytest

from src.api import (
    HttpControlServerService,
    SpectrumStreamConstants,
    SpectrumStreamService,
    SseClientChannel,
    SseClientRegistry,
    SsePopOutcome,
)
from src.diagnostics import RuntimeLog
from tests.support.fake_spectrum_source import FakeSpectrumSource
from tests.support.sse_test_client import SseTestClient


class TestSpectrumStream:
    """M15 step S3: GET /api/spectrum/stream."""

    @pytest.fixture(autouse=True)
    def m_note_threads(self) -> bool:
        """Remember the threads that already run, so only the test's own are counted."""
        try:
            self.m_before: frozenset[threading.Thread] = frozenset(threading.enumerate())
            return True
        except Exception:
            raise
        finally:
            pass

    def m_publishers(self) -> int:
        """Return the number of live publisher threads started since the test began."""
        try:
            return sum(
                thread.name == SpectrumStreamConstants.THREAD_NAME
                for thread in set(threading.enumerate()) - self.m_before
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Until(is_done: Callable[[], bool], timeout_s: float = 3.0) -> bool:
        """Poll until is_done returns True or the timeout passes."""
        try:
            deadline = time.monotonic() + timeout_s
            while time.monotonic() < deadline:
                if is_done():
                    return True
                time.sleep(0.005)
            return is_done()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_NextMessage(channel: SseClientChannel) -> dict:
        """Return the JSON body of the next frame on the channel."""
        try:
            outcome, frame = channel.m_pop(3.0)
            assert outcome == SsePopOutcome.FRAME
            assert b"event: spectrum\n" in frame
            return json.loads(frame.decode("utf-8").split("data: ", 1)[1])
        except Exception:
            raise
        finally:
            pass

    def test_source_runs_from_first_to_last_client(self) -> None:
        """Starting the service runs nothing; two clients share one start and one stop."""
        source = FakeSpectrumSource()
        service = SpectrumStreamService(source)
        try:
            assert service.m_start()
            assert source.m_starts == 0 and self.m_publishers() == 0
            first = service.m_open_client().m_get_data()
            second = service.m_open_client().m_get_data()
            assert first is not None and second is not None
            assert source.m_starts == 1 and self.m_publishers() == 1
            assert service.m_close_client(first)
            assert source.m_stops == 0 and self.m_publishers() == 1
            assert service.m_close_client(first)
            assert source.m_stops == 0
            assert service.m_close_client(second)
            assert source.m_stops == 1 and self.m_publishers() == 0
            assert service.m_close_client(second)
            assert source.m_stops == 1 and source.m_unbalanced == 0
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_inactive_pictures_are_still_sent(self) -> None:
        """Messages continue while inactive, with every key and a rising sequence."""
        source = FakeSpectrumSource()
        service = SpectrumStreamService(source)
        try:
            service.m_start()
            channel = service.m_open_client().m_get_data()
            assert channel is not None
            first = self.c_NextMessage(channel)
            second = self.c_NextMessage(channel)
            assert first["active"] is False and second["active"] is False
            assert second["seq"] > first["seq"]
            assert list(first) == ["v", "seq", "active", "freqs_hz", "before_db", "after_db"]
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_publisher_is_paced_at_30_hz(self) -> None:
        """The injected clock and wait see one period between two pictures."""
        now = [0.0]
        delays: list[float] = []
        finished = threading.Event()

        def read_clock() -> float:
            """Return the synthetic monotonic time in seconds."""
            return now[0]

        def advance(delay_s: float) -> bool:
            """Advance the synthetic clock and end the loop after 30 rounds."""
            delays.append(delay_s)
            now[0] += delay_s
            if len(delays) < 30:
                return False
            finished.set()
            return True

        source = FakeSpectrumSource()
        service = SpectrumStreamService(source, clock=read_clock, wait=advance)
        try:
            service.m_start()
            assert service.m_open_client().m_is_ok()
            assert finished.wait(3.0)
            assert source.m_reads == 30
            assert all(abs(delay - 1.0 / 30.0) < 1e-9 for delay in delays)
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_refused_before_start_after_stop_and_restartable(self) -> None:
        """Only between m_start and m_stop are clients accepted; a late close is harmless."""
        source = FakeSpectrumSource()
        service = SpectrumStreamService(source)
        try:
            early = service.m_open_client()
            assert early.m_is_err()
            assert early.m_get_message() == SpectrumStreamConstants.MSG_STOPPED
            service.m_start()
            channel = service.m_open_client().m_get_data()
            assert channel is not None
            assert service.m_stop()
            assert not channel.m_push(b"x")
            assert source.m_stops == 1 and self.m_publishers() == 0
            assert service.m_open_client().m_is_err()
            assert service.m_close_client(channel)
            assert service.m_stop()
            assert source.m_stops == 1
            service.m_start()
            assert service.m_open_client().m_is_ok()
            assert source.m_starts == 2 and source.m_unbalanced == 0
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_client_cap(self) -> None:
        """A client above the cap is refused and does not disturb the running source."""
        source = FakeSpectrumSource()
        service = SpectrumStreamService(source, SseClientRegistry(1))
        try:
            service.m_start()
            channel = service.m_open_client().m_get_data()
            assert channel is not None
            refused = service.m_open_client()
            assert refused.m_get_message() == SpectrumStreamConstants.MSG_CAPACITY
            assert source.m_starts == 1 and source.m_stops == 0
            service.m_close_client(channel)
            assert source.m_stops == 1
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_source_that_cannot_start_leaves_nothing_behind(self) -> None:
        """A False or raising m_start refuses the client without a thread or a kept channel."""
        source = FakeSpectrumSource(start_ok=False)
        registry = SseClientRegistry()
        service = SpectrumStreamService(source, registry)
        try:
            service.m_start()
            assert service.m_open_client().m_is_err()
            source.m_start_ok, source.m_start_raises = True, True
            assert service.m_open_client().m_is_err()
            assert registry.m_get_client_count() == 0 and self.m_publishers() == 0
            source.m_start_raises = False
            assert service.m_open_client().m_is_ok()
            assert source.m_starts == 1 and source.m_unbalanced == 0
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_first_failed_picture_of_a_run_is_logged(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A failing analyzer leaves one log entry per run, not thirty a second."""
        logged: list[str] = []

        def note_error(message: str, *args: object, **kwargs: object) -> bool:
            """Collect the message instead of writing it."""
            _ = (args, kwargs)
            logged.append(message)
            return True

        source = FakeSpectrumSource()
        source.m_frame_raises = True
        service = SpectrumStreamService(source)
        monkeypatch.setattr(RuntimeLog, "s_Error", note_error)
        try:
            service.m_start()
            for run in (1, 2):
                channel = service.m_open_client().m_get_data()
                assert channel is not None
                wanted = source.m_reads + 3
                assert self.c_Until(lambda wanted=wanted: source.m_reads >= wanted, 10.0)
                assert service.m_close_client(channel)
                assert logged == [SpectrumStreamConstants.MSG_NOT_MEASURED] * run
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_missing_or_failing_pictures_do_not_end_the_loop(self) -> None:
        """None and exceptions are skipped; the same thread sends again afterwards."""
        source = FakeSpectrumSource()
        source.m_frame_missing = True
        service = SpectrumStreamService(source)
        try:
            assert not service.m_publish_once()
            service.m_start()
            channel = service.m_open_client().m_get_data()
            assert channel is not None
            assert self.c_Until(lambda: source.m_reads >= 4)
            source.m_frame_raises = True
            reads = source.m_reads
            assert self.c_Until(lambda: source.m_reads >= reads + 3)
            assert channel.m_get_pending_count() == 0
            source.m_frame_raises = source.m_frame_missing = False
            assert self.c_NextMessage(channel)["seq"] == 1
            assert self.m_publishers() == 1
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_hanging_thread_refuses_clients_until_it_ends(self) -> None:
        """A publisher that misses the join timeout is never joined by a second one."""
        source = FakeSpectrumSource()
        source.m_hold = threading.Event()
        service = SpectrumStreamService(source)
        try:
            service.m_start()
            channel = service.m_open_client().m_get_data()
            assert channel is not None and source.m_entered.wait(3.0)
            service.m_close_client(channel)
            assert source.m_stops == 1
            refused = service.m_open_client()
            assert refused.m_is_err()
            assert refused.m_get_message() == SpectrumStreamConstants.MSG_BUSY
            assert source.m_starts == 1 and self.m_publishers() == 1
            source.m_hold.set()
            assert self.c_Until(lambda: self.m_publishers() == 0)
            assert service.m_open_client().m_is_ok()
            assert source.m_starts == 2 and self.m_publishers() == 1
            assert source.m_unbalanced == 0
        except Exception:
            raise
        finally:
            source.m_hold.set()
            service.m_stop()

    def test_quick_cycles_from_several_threads(self) -> None:
        """Racing opens and closes keep starts and stops paired and leave no thread."""
        source = FakeSpectrumSource()
        service = SpectrumStreamService(source, SseClientRegistry(8))
        failures: list[str] = []

        def cycle() -> bool:
            """Open and close a client many times."""
            try:
                for _ in range(40):
                    opened = service.m_open_client()
                    channel = opened.m_get_data()
                    if channel is None:
                        failures.append(opened.m_get_message())
                        continue
                    service.m_close_client(channel)
                return True
            except Exception as exc:
                failures.append(str(exc))
                return False
            finally:
                pass

        try:
            service.m_start()
            threads = [threading.Thread(target=cycle) for _ in range(6)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(30.0)
            assert not any(thread.is_alive() for thread in threads)
            assert failures == []
            assert source.m_starts == source.m_stops >= 1
            assert source.m_unbalanced == 0 and not source.m_running
            assert self.m_publishers() == 0
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_live_route_streams_and_stops_with_the_last_viewer(self) -> None:
        """Real server on a free loopback port: frames arrive; disconnecting stops the source."""
        source = FakeSpectrumSource()
        service = SpectrumStreamService(source)
        server = HttpControlServerService(host="127.0.0.1", port=0, streams=(service,))
        clients: list[SseTestClient] = []
        try:
            assert server.m_start().m_is_ok()
            port = server.m_get_port()
            route = SpectrumStreamConstants.ROUTE_SPECTRUM_STREAM
            clients = [SseTestClient(port, route), SseTestClient(port, route)]
            for client in clients:
                assert client.m_response.status == 200
                events = client.m_wait_for(3, event=SpectrumStreamConstants.EVENT_NAME)
                assert len(events) >= 3
                assert events[0][3]["before_db"] == [-20.0, -30.1]
            assert source.m_starts == 1
            for client in clients:
                client.m_close()
                client.m_response.close()
            assert self.c_Until(lambda: source.m_stops == 1, 5.0)
            assert self.c_Until(lambda: self.m_publishers() == 0)
        except Exception:
            raise
        finally:
            for client in clients:
                client.m_close()
            server.m_stop()
        assert service.m_open_client().m_is_err()

    def test_route_without_service_is_not_found(self) -> None:
        """A server built without the spectrum stream answers 404."""
        server = HttpControlServerService(host="127.0.0.1", port=0)
        assert server.m_start().m_is_ok()
        connection = http.client.HTTPConnection("127.0.0.1", server.m_get_port(), timeout=5.0)
        try:
            connection.request("GET", SpectrumStreamConstants.ROUTE_SPECTRUM_STREAM)
            assert connection.getresponse().status == 404
        except Exception:
            raise
        finally:
            connection.close()
            server.m_stop()
