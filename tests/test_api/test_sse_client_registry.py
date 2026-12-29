"""Unit tests for SseClientChannel and SseClientRegistry (bounded drop-oldest fan-out)."""

import threading

import pytest

from src.api import (
    SseClientChannel,
    SseClientRegistry,
    SsePopOutcome,
    TelemetryStreamConstants,
)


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
            assert first == (SsePopOutcome.FRAME, b"b")
            assert second == (SsePopOutcome.FRAME, b"c")
        except Exception:
            raise
        finally:
            pass

    def test_channel_pop_reports_a_timeout(self) -> None:
        """m_pop(0.05) on an empty open channel reports a timeout."""
        try:
            ch = SseClientChannel(2)
            res = ch.m_pop(0.05)
            assert res == (SsePopOutcome.TIMEOUT, b"")
        except Exception:
            raise
        finally:
            pass

    def test_closed_channel_returns_error_and_refuses_pushes(self) -> None:
        """After m_close the pop reports the closed channel and pushes are rejected."""
        try:
            ch = SseClientChannel(2)
            assert ch.m_close()
            assert not ch.m_push(b"x")
            res = ch.m_pop(0.05)
            assert res == (SsePopOutcome.CLOSED, b"")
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
            assert not a.m_push(b"x")
            assert reg.m_unregister(a)
            assert reg.m_get_client_count() == 1
            assert reg.m_broadcast(b"g") == 1
            assert reg.m_register(2).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_close_all_wakes_blocked_pop(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """m_close_all releases a thread blocked in m_pop long before its own timeout."""
        try:
            reg = SseClientRegistry()
            blocked = threading.Event()
            make_condition = threading.Condition

            def Make_Reporting_Condition() -> threading.Condition:
                """A condition that tells when a thread goes to sleep on it."""
                condition = make_condition()
                sleep_on_it = condition.wait

                def Report_Wait(timeout: float | None = None) -> bool:
                    """Called with the condition held, so a close runs only after the sleep."""
                    blocked.set()
                    return sleep_on_it(timeout)

                monkeypatch.setattr(condition, "wait", Report_Wait)
                return condition

            with monkeypatch.context() as patch:
                patch.setattr(threading, "Condition", Make_Reporting_Condition)
                ch = reg.m_register(2).m_get_data()
            assert ch is not None
            outcomes: list[SsePopOutcome] = []

            def waiter() -> None:
                """Block on m_pop and record how the wait ended."""
                outcomes.append(ch.m_pop(60.0)[0])

            thread = threading.Thread(target=waiter, daemon=True)
            thread.start()
            assert blocked.wait(20.0)
            assert reg.m_close_all()
            thread.join(20.0)
            assert outcomes == [SsePopOutcome.CLOSED]
            assert reg.m_get_client_count() == 0
        except Exception:
            raise
        finally:
            pass
