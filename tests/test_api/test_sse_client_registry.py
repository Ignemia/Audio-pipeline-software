"""Unit tests for SseClientChannel and SseClientRegistry (bounded drop-oldest fan-out)."""

import threading
import time

from src.api import SseClientChannel, SseClientRegistry, TelemetryStreamConstants
from src.dsp_core import StatusCode


class TestSseClientRegistry:
    """T-M04-02..05: bounded channel semantics, client cap, broadcast and shutdown wake-up."""

    def test_channel_drops_oldest_when_full(self) -> None:
        """Capacity 2: pushing 3 frames keeps the newest 2 and reports dropped == 1."""
        try:
            ch = SseClientChannel(2)
            assert ch.m_push(b"a")
            assert ch.m_push(b"b")
            assert ch.m_push(b"c")
            assert ch.m_get_dropped_count() == 1
            first = ch.m_pop(0.05)
            second = ch.m_pop(0.05)
            assert first.m_get_data() == b"b"
            assert second.m_get_data() == b"c"
        except Exception:
            raise
        finally:
            pass

    def test_channel_pop_times_out_with_warning(self) -> None:
        """m_pop(0.05) on an empty open channel returns a WARNING result."""
        try:
            ch = SseClientChannel(2)
            res = ch.m_pop(0.05)
            assert res.m_is_err()
            assert res.m_get_code() == StatusCode.WARNING
        except Exception:
            raise
        finally:
            pass

    def test_closed_channel_returns_error_and_refuses_pushes(self) -> None:
        """After m_close the pop result is ERROR and pushes are rejected."""
        try:
            ch = SseClientChannel(2)
            assert not ch.m_is_closed()
            assert ch.m_close()
            assert ch.m_is_closed()
            assert not ch.m_push(b"x")
            res = ch.m_pop(0.05)
            assert res.m_is_err()
            assert res.m_get_code() == StatusCode.ERROR
        except Exception:
            raise
        finally:
            pass

    def test_registry_rejects_ninth_client(self) -> None:
        """The 9th m_register returns ERROR and the count stays at the cap."""
        try:
            reg = SseClientRegistry()
            for _ in range(TelemetryStreamConstants.MAX_CLIENTS):
                assert reg.m_register(2).m_is_ok()
            ninth = reg.m_register(2)
            assert ninth.m_is_err()
            assert reg.m_get_client_count() == TelemetryStreamConstants.MAX_CLIENTS
        except Exception:
            raise
        finally:
            pass

    def test_broadcast_reaches_every_open_channel_and_unregister_frees_slot(self) -> None:
        """Broadcast returns the delivered count; unregister closes the channel and frees a slot."""
        try:
            reg = SseClientRegistry(2)
            a = reg.m_register(2).m_get_data()
            b = reg.m_register(2).m_get_data()
            assert a is not None and b is not None
            assert reg.m_broadcast(b"f") == 2
            assert reg.m_unregister(a)
            assert a.m_is_closed()
            assert reg.m_unregister(a)
            assert reg.m_get_client_count() == 1
            assert reg.m_broadcast(b"g") == 1
            assert reg.m_register(2).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_close_all_wakes_blocked_pop(self) -> None:
        """m_close_all releases a thread blocked in m_pop within 100 ms."""
        try:
            reg = SseClientRegistry()
            ch = reg.m_register(2).m_get_data()
            assert ch is not None
            woke: list[float] = []

            def waiter() -> None:
                """Block on m_pop and record how long the wait took."""
                start_time = time.perf_counter()
                ch.m_pop(5.0)
                woke.append(time.perf_counter() - start_time)

            thread = threading.Thread(target=waiter, daemon=True)
            thread.start()
            time.sleep(0.05)
            t_close = time.perf_counter()
            assert reg.m_close_all()
            thread.join(1.0)
            assert not thread.is_alive()
            assert time.perf_counter() - t_close < 0.1
            assert woke
            assert reg.m_get_client_count() == 0
        except Exception:
            raise
        finally:
            pass
