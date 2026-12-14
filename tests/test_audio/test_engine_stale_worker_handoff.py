"""Stuck worker tests: the engine never runs two DSP workers on the same node state."""

import threading
from pathlib import Path

import pytest

from src.audio import AudioEngineConfig, AudioEngineConstants, AudioEngineStatus
from src.dsp_core import ServiceResult
from tests.support.engine_command_test_constants import EngineCommandTestConstants
from tests.support.engine_stack import EngineStack


class TestEngineStaleWorkerHandoff:
    """A worker that outlives the stop() join blocks restart until it has exited."""

    @staticmethod
    def c_StartGatedStack(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, gate: threading.Event
    ) -> EngineStack:
        """Start an engine whose worker is held inside its first block by ``gate``."""
        try:
            monkeypatch.setattr(
                AudioEngineConstants,
                "STOP_JOIN_TIMEOUT_S",
                EngineCommandTestConstants.SHORT_JOIN_S,
            )
            stack = EngineStack(tmp_path)
            stack.m_probe.m_gate = gate
            assert stack.m_engine.m_start().m_is_ok()
            stack.m_stream().m_inject_samples(stack.m_block(0))
            assert stack.m_probe.m_entered.wait(EngineCommandTestConstants.WAIT_S)
            return stack
        except Exception:
            raise
        finally:
            pass

    def test_stuck_worker_refuses_restart_until_it_exits(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify no second worker or reallocation while the old block is still running."""
        try:
            gate = threading.Event()
            stack = self.c_StartGatedStack(tmp_path, monkeypatch, gate)
            engine = stack.m_engine
            executor = engine.m_command_executor
            old_worker = engine.m_worker_thread
            assert old_worker is not None
            try:
                stop_res = engine.m_stop()
                assert stop_res.m_get_message() == AudioEngineConstants.MSG_WORKER_STUCK
                assert engine.m_get_status() == AudioEngineStatus.ERROR
                assert executor.m_is_attached_worker(old_worker)

                assert engine.m_start().m_is_err()
                assert engine.m_reconfigure(AudioEngineConfig(input_device_index=1)).m_is_err()
                assert engine.m_get_status() == AudioEngineStatus.ERROR
                assert engine.m_worker_thread is old_worker

                gate.set()
                old_worker.join(timeout=EngineCommandTestConstants.WAIT_S)
                assert not old_worker.is_alive() and not executor.m_is_attached()

                assert engine.m_start().m_is_ok()
                assert engine.m_worker_thread is not old_worker
                res = executor.m_execute(
                    lambda: ServiceResult.s_Ok(threading.current_thread().name),
                    EngineCommandTestConstants.COMMAND_TIMEOUT_S,
                )
                assert res.m_get_data() == AudioEngineConstants.WORKER_THREAD_NAME
            finally:
                gate.set()
                assert engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_stuck_stop_on_a_lost_mic_stays_input_lost(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify the reconnect watcher keeps retrying (KD-017) when the worker is stuck."""
        try:
            gate = threading.Event()
            stack = self.c_StartGatedStack(tmp_path, monkeypatch, gate)
            engine = stack.m_engine
            old_worker = engine.m_worker_thread
            assert old_worker is not None
            try:
                assert engine.m_stop(AudioEngineStatus.INPUT_LOST).m_is_err()
                assert engine.m_get_status() == AudioEngineStatus.INPUT_LOST
                gate.set()
                old_worker.join(timeout=EngineCommandTestConstants.WAIT_S)
                assert not old_worker.is_alive()
                assert engine.m_stop(AudioEngineStatus.INPUT_LOST).m_is_ok()
            finally:
                gate.set()
                assert engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass
