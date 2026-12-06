"""Stale worker handoff and stop-timeout isolation tests."""

import threading
from pathlib import Path

import pytest

from src.audio import AudioEngineConstants
from src.dsp_core import ServiceResult
from tests.support.engine_command_test_constants import EngineCommandTestConstants
from tests.support.engine_stack import EngineStack


class TestEngineStaleWorkerHandoff:
    """An old worker that outlives the stop() join cannot detach or race its successor."""

    def test_stale_worker_exit_leaves_the_restarted_worker_attached(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify restarting while an old worker finishes never detaches the new worker."""
        try:
            monkeypatch.setattr(
                AudioEngineConstants,
                "STOP_JOIN_TIMEOUT_S",
                EngineCommandTestConstants.SHORT_JOIN_S,
            )
            stack = EngineStack(tmp_path)
            executor = stack.m_engine.m_command_executor
            gate = threading.Event()
            stack.m_probe.m_gate = gate
            assert stack.m_engine.m_start().m_is_ok()
            old_worker = stack.m_engine.m_worker_thread
            assert old_worker is not None
            try:
                stack.m_stream().m_inject_samples(stack.m_block(0))
                assert stack.m_probe.m_entered.wait(EngineCommandTestConstants.WAIT_S)

                assert stack.m_engine.m_stop().m_is_ok()
                assert old_worker.is_alive()
                assert executor.m_is_attached() is False

                assert stack.m_engine.m_start().m_is_ok()
                new_worker = stack.m_engine.m_worker_thread
                assert new_worker is not None and new_worker is not old_worker
                assert executor.m_is_attached() is True

                gate.set()
                old_worker.join(timeout=EngineCommandTestConstants.WAIT_S)
                assert not old_worker.is_alive()

                assert executor.m_is_attached() is True
                assert executor.m_is_attached_worker(new_worker) is True
                res = executor.m_execute(
                    lambda: ServiceResult.s_Ok(threading.current_thread().name),
                    EngineCommandTestConstants.COMMAND_TIMEOUT_S,
                )
                assert res.m_get_data() == AudioEngineConstants.WORKER_THREAD_NAME
                assert threading.current_thread() is not new_worker
            finally:
                gate.set()
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_stale_worker_stops_even_though_the_restart_cleared_the_stop_event(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify stale worker exits cleanly even after m_start resets shared stop event."""
        try:
            monkeypatch.setattr(
                AudioEngineConstants,
                "STOP_JOIN_TIMEOUT_S",
                EngineCommandTestConstants.SHORT_JOIN_S,
            )
            stack = EngineStack(tmp_path)
            gate = threading.Event()
            stack.m_probe.m_gate = gate
            assert stack.m_engine.m_start().m_is_ok()
            old_worker = stack.m_engine.m_worker_thread
            assert old_worker is not None
            try:
                stack.m_stream().m_inject_samples(stack.m_block(0))
                assert stack.m_probe.m_entered.wait(EngineCommandTestConstants.WAIT_S)
                assert stack.m_engine.m_stop().m_is_ok()
                assert stack.m_engine.m_start().m_is_ok()
                gate.set()
                old_worker.join(timeout=EngineCommandTestConstants.WAIT_S)
                assert not old_worker.is_alive()
            finally:
                gate.set()
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass
