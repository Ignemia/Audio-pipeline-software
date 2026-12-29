"""Unit tests for TelemetryStreamService (30 Hz publisher thread and client lifecycle)."""

import threading
import time
from unittest.mock import MagicMock

import pytest

from src.api import (
    SseClientRegistry,
    SseStreamConstants,
    TelemetryStreamConstants,
    TelemetryStreamService,
)
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult
from src.visualizer import PipelineTelemetryPacket
from tests.support.fake_telemetry_source import FakeTelemetrySource


class TestTelemetryStreamService:
    """T-M04-06 / T-M04-07: cadence, de-duplication, shutdown."""

    def test_publishes_at_stream_rate_and_dedupes(self) -> None:
        """Injected clock: 30 Hz cadence; an unchanged timestamp_ns is not re-sent."""
        try:
            now = [0.0]

            def clock() -> float:
                """Return the synthetic monotonic clock time in seconds."""
                return now[0]

            def advance_clock(delay_s: float) -> bool:
                """Advance the synthetic clock and stop once one second elapses."""
                now[0] += max(0.0, delay_s)
                return now[0] >= 1.0

            source = FakeTelemetrySource(fresh=True)
            registry = SseClientRegistry()
            service = TelemetryStreamService(
                source, registry, clock=clock, wait=advance_clock
            )
            channel = service.m_open_client().m_get_data()
            assert channel is not None
            service.m_run_loop()
            status = service.m_get_status_dict()
            sent = int(str(status["seq"]))
            assert 27 <= sent <= 33
            assert channel.m_get_dropped_count() >= sent - 3

            stale = FakeTelemetrySource(fresh=False)
            stale.m_stamp = 5
            svc2 = TelemetryStreamService(stale, SseClientRegistry())
            for _ in range(10):
                svc2.m_publish_once()
            assert svc2.m_get_status_dict()["seq"] == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_failing_source_is_logged_once(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Without the entry the page only shows values that stand still."""
        try:
            log_error = MagicMock()
            monkeypatch.setattr(RuntimeLog, "s_Error", log_error)
            source = MagicMock()
            source.m_get_latest.side_effect = RuntimeError("no packet")
            service = TelemetryStreamService(source, SseClientRegistry())
            for _ in range(3):
                assert service.m_publish_once() is False
            log_error.assert_called_once()
        except Exception:
            raise
        finally:
            pass

    def test_a_client_that_gets_no_first_packet_keeps_no_place(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A page reconnects by itself: refused clients must not fill the places."""
        try:
            source = FakeTelemetrySource(fresh=True)
            service = TelemetryStreamService(source, SseClientRegistry())
            with monkeypatch.context() as broken:
                failure = MagicMock(side_effect=RuntimeError("no packet"))
                broken.setattr(source, "m_get_latest", failure)
                for _ in range(SseStreamConstants.MAX_CLIENTS + 1):
                    assert service.m_open_client().m_is_err()
                assert failure.call_count == SseStreamConstants.MAX_CLIENTS + 1
            assert service.m_get_status_dict()["clients"] == 0
            assert service.m_open_client().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_nothing_is_written_while_no_page_is_open(self) -> None:
        """The loop leaves the source alone; a page that opens gets a frame of that moment."""
        try:
            source = FakeTelemetrySource(fresh=False)
            rounds = [0]

            def count_rounds(_delay_s: float) -> bool:
                """Stop after five rounds, each with a newer packet."""
                rounds[0] += 1
                source.m_stamp += 1
                return rounds[0] % 5 == 0

            service = TelemetryStreamService(source, SseClientRegistry(), wait=count_rounds)
            service.m_run_loop()
            assert service.m_get_status_dict()["seq"] == 0
            first = service.m_open_client().m_get_data()
            assert first is not None
            service.m_run_loop()
            assert service.m_get_status_dict()["seq"] == 5
            assert service.m_close_client(first)
            service.m_run_loop()
            second = service.m_open_client().m_get_data()
            assert second is not None
            _outcome, frame = second.m_pop(0.0)
            assert f'"t_ns":{source.m_stamp}'.encode() in frame
        except Exception:
            raise
        finally:
            pass

    def test_stop_joins_thread_and_closes_clients(self) -> None:
        """m_stop returns True, the thread is gone and every channel is closed."""
        try:
            before = set(threading.enumerate())
            source = FakeTelemetrySource(fresh=True)
            svc = TelemetryStreamService(source, SseClientRegistry())
            assert svc.m_start()
            try:
                assert svc.m_start()
                channel = svc.m_open_client().m_get_data()
                assert channel is not None
                assert svc.m_stop()
                assert not channel.m_push(b"x")
                names = [t.name for t in set(threading.enumerate()) - before]
                assert TelemetryStreamConstants.THREAD_NAME not in names
                assert svc.m_get_status_dict()["clients"] == 0
            finally:
                svc.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_restart_while_the_publisher_is_busy_keeps_one_thread(self) -> None:
        """KD-066: a stop that timed out and a new start never leave two publishers."""
        release = threading.Event()
        entered = threading.Event()

        class _SlowSource(FakeTelemetrySource):
            """Hangs until released."""

            def m_get_latest(self) -> ServiceResult[PipelineTelemetryPacket]:
                """Block the publisher."""
                try:
                    entered.set()
                    release.wait(5.0)
                    return super().m_get_latest()
                except Exception:
                    raise
                finally:
                    pass

        before = set(threading.enumerate())
        registry = SseClientRegistry()
        registry.m_register(SseStreamConstants.CHANNEL_CAPACITY)  # an open page to publish for
        svc = TelemetryStreamService(_SlowSource(fresh=True), registry)
        try:
            assert svc.m_start() and entered.wait(5.0)
            assert not svc.m_stop() and svc.m_start()
            release.set()
            time.sleep(0.1)
            names = [thread.name for thread in set(threading.enumerate()) - before]
            assert names.count(TelemetryStreamConstants.THREAD_NAME) == 1
            assert svc.m_get_status_dict()["running"] is True
        except Exception:
            raise
        finally:
            release.set()
            assert svc.m_stop()

    def test_open_client_gets_latest_packet_and_respects_cap(self) -> None:
        """A new client receives the newest frame immediately; the cap yields an ERROR result."""
        try:
            source = FakeTelemetrySource(fresh=False)
            source.m_stamp = 9
            svc = TelemetryStreamService(source, SseClientRegistry(1))
            ch = svc.m_open_client().m_get_data()
            assert ch is not None
            _outcome, first = ch.m_pop(0.05)
            assert b"event: telemetry" in first
            assert svc.m_open_client().m_is_err()
            assert svc.m_close_client(ch)
            assert svc.m_get_status_dict()["clients"] == 0
            headers = svc.m_get_stream_headers()
            assert headers["Content-Type"] == SseStreamConstants.CONTENT_TYPE
            assert "no-cache" in headers["Cache-Control"]
        except Exception:
            raise
        finally:
            pass
