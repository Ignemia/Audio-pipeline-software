"""T-ORR-07..09: reconnect never reopens after shutdown; no second supervisor thread."""

import threading
from typing import Any
from unittest.mock import MagicMock

import pytest

from src.audio import OutputSinkJsonKeys, OutputSinkState, ReconnectConstants, ReconnectSupervisor
from src.config import SettingsJsonKeys
from src.dsp_core import ServiceResult
from tests.support.output_routing_rig import OutputRoutingRig
from tests.support.wait_reporting_lock import WaitReportingLock

CABLE = OutputRoutingRig.CABLE
BLOCKED_STOP_TIMEOUT_S = 0.05
JOIN_TIMEOUT_S = 10.0
MAX_STOP_CHECKS = 16


class TestOutputReconnectShutdown:
    """Review fixes for ce19043: shutdown ordering and supervisor thread lifecycle."""

    @staticmethod
    def s_CountReconnectThreads(before: set[threading.Thread]) -> int:
        """Return how many threads that are not in ``before`` carry the reconnect name."""
        try:
            name = ReconnectConstants.OUTPUT_THREAD_NAME
            started = set(threading.enumerate()) - before
            return sum(1 for t in started if t.name == name and t.is_alive())
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_MasterStreaming(rig: OutputRoutingRig) -> bool:
        """Return True while the master sink reports the streaming state."""
        try:
            status = rig.m_engine.m_get_output_bus().m_get_master().m_get_status_dict()
            return status[OutputSinkJsonKeys.STATE] == OutputSinkState.STREAMING.value
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_ConfirmStopped(rig: OutputRoutingRig) -> bool:
        """Drive the sink's stop confirmation until it marks the stopped stream retryable."""
        try:
            sink = rig.m_engine.m_get_output_bus().m_get_master()
            for _ in range(MAX_STOP_CHECKS):
                if sink.m_close_if_stopped():
                    break
            return sink.m_is_retryable()
        except Exception:
            raise
        finally:
            pass

    def test_blocked_pass_does_not_reopen_after_shutdown(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T-ORR-07: a pass blocked on the gate at stop leaves nothing open after shutdown.

        The pass outlives a timed-out supervisor stop, then is mid-reopen of the stopped master
        (resolving the device) when m_shutdown runs. Shutdown waits for it on the gate and
        closes last, so the master ends closed, and a later pass attempts nothing.
        """
        try:
            gate = WaitReportingLock()
            rig = OutputRoutingRig(write_lock=gate)
            try:
                rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                stream = rig.m_factory.m_last_output_stream
                assert stream is not None
                stream.m_stop()
                assert self.s_ConfirmStopped(rig)
                factory = rig.m_factory
                discovery = rig.m_discovery
                get_output_devices = discovery.m_get_output_devices
                in_resolve = threading.Event()
                release_resolve = threading.Event()

                def slow_outputs(*args: Any, **kwargs: Any) -> Any:
                    """Block the first device enumeration call until released."""
                    if not in_resolve.is_set():
                        in_resolve.set()
                        release_resolve.wait(JOIN_TIMEOUT_S)
                    return get_output_devices(*args, **kwargs)

                entered = threading.Event()

                def retry_pass() -> int:
                    """Signal entry and invoke m_retry_failed."""
                    entered.set()
                    return rig.m_routing.m_retry_failed()

                sup = ReconnectSupervisor(retry_pass, 0.01, 0.05)
                with rig.m_lock:
                    monkeypatch.setattr(discovery, "m_get_output_devices", slow_outputs)
                    assert sup.m_start()
                    assert entered.wait(JOIN_TIMEOUT_S)
                    assert not sup.m_stop(BLOCKED_STOP_TIMEOUT_S)
                    assert sup.m_is_running()
                assert in_resolve.wait(JOIN_TIMEOUT_S)
                shutdown = threading.Thread(target=rig.m_routing.m_shutdown)
                gate.m_waiting.clear()  # the pass waited at the gate too, before it got in
                shutdown.start()
                assert gate.m_waiting.wait(JOIN_TIMEOUT_S), "shutdown must wait for the gate"
                assert shutdown.is_alive()
                release_resolve.set()
                shutdown.join(JOIN_TIMEOUT_S)
                assert not shutdown.is_alive()
                assert sup.m_stop(JOIN_TIMEOUT_S)
                opens = len(factory.m_output_opens)
                assert not self.s_MasterStreaming(rig)
                assert rig.m_routing.m_retry_failed() == 0
                assert len(factory.m_output_opens) == opens
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_start_after_timed_out_stop_keeps_one_thread(self) -> None:
        """T-ORR-08: a start lets the busy thread go on; after a full stop it starts a new one."""
        try:
            before = set(threading.enumerate())
            release = threading.Event()
            entered = threading.Event()

            def retry_pass() -> int:
                """Block the retry pass until released."""
                entered.set()
                release.wait(JOIN_TIMEOUT_S)
                return 0

            sup = ReconnectSupervisor(retry_pass, 0.01, 0.05)
            try:
                assert sup.m_start()
                assert entered.wait(JOIN_TIMEOUT_S)
                assert not sup.m_stop(BLOCKED_STOP_TIMEOUT_S)
                assert sup.m_is_running()
                assert sup.m_start()
                assert self.s_CountReconnectThreads(before) == 1
                release.set()
                assert sup.m_stop(JOIN_TIMEOUT_S)
                assert not sup.m_is_running()
                assert self.s_CountReconnectThreads(before) == 0
                assert sup.m_start()
                assert sup.m_is_running()
                assert self.s_CountReconnectThreads(before) == 1
            finally:
                release.set()
                sup.m_stop(JOIN_TIMEOUT_S)
        except Exception:
            raise
        finally:
            pass

    def test_shutdown_makes_every_reopen_a_no_op(self) -> None:
        """T-ORR-09: after m_shutdown, apply, PUT, refresh and retry never open a stream."""
        try:
            rig = OutputRoutingRig()
            try:
                rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                assert self.s_MasterStreaming(rig)
                assert rig.m_routing.m_shutdown()
                assert rig.m_routing.m_is_shut_down()
                assert not self.s_MasterStreaming(rig)
                opens = len(rig.m_factory.m_output_opens)
                assert not rig.m_routing.m_apply_saved()
                rig.m_ctrl.m_put_routing({}, {SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                rig.m_routing.m_run_refresh(lambda: ServiceResult.s_Ok([]))
                assert rig.m_routing.m_retry_failed() == 0
                assert rig.m_routing.m_shutdown()
                assert len(rig.m_factory.m_output_opens) == opens
                assert not self.s_MasterStreaming(rig)
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_an_error_while_reopening_fails_the_pass(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Both outputs get their turn, then the pass raises; a routing request only says no."""
        rig = OutputRoutingRig()
        try:
            rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
            bus = rig.m_engine.m_get_output_bus()
            opened: list[str] = []
            for name, sink in (("master", bus.m_get_master()), ("monitor", bus.m_get_monitor())):
                monkeypatch.setattr(sink, "m_is_retryable", lambda: True)
                monkeypatch.setattr(sink, "m_close", lambda name=name: opened.append(name) or True)
            broken = MagicMock(side_effect=OSError("no such stream"))
            monkeypatch.setattr(bus.m_get_master(), "m_is_open_on", broken)
            with pytest.raises(RuntimeError, match="no such stream"):
                rig.m_routing.m_retry_failed()
            assert opened == ["monitor"]
            assert not rig.m_routing.m_apply_master()
            monkeypatch.undo()
        except Exception:
            raise
        finally:
            rig.m_close()
