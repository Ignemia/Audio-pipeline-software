"""Stuck worker tests: the engine never runs two DSP workers on the same node state."""

import threading
from pathlib import Path
from typing import cast

import pytest

from src.audio import (
    AudioEngineConfig,
    AudioEngineConstants,
    AudioEngineStatus,
    WorkerCommandExecutor,
)
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioPipelineService
from tests.support.engine_command_test_constants import EngineCommandTestConstants
from tests.support.engine_stack import EngineStack


class TestEngineStaleWorkerHandoff:
    """A worker that outlives the stop() join blocks restart until it has exited."""

    def test_stuck_worker_refuses_restart_until_it_exits(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify no second worker or reallocation while the old block is still running."""
        try:
            gate = threading.Event()
            stack = EngineStack.s_StartGated(tmp_path, monkeypatch, gate)
            engine = stack.m_engine
            executor = cast(WorkerCommandExecutor, engine.m_get_command_executor())
            old_worker = engine.m_worker_thread
            assert old_worker is not None
            try:
                stop_res = engine.m_stop()
                assert stop_res.m_get_message() == AudioEngineConstants.MSG_WORKER_STUCK
                assert engine.m_get_status() == AudioEngineStatus.ERROR
                assert executor.m_is_attached_worker(old_worker)

                assert engine.m_start().m_is_err()
                assert engine.m_reconfigure(AudioEngineConfig(m_input_device_index=1)).m_is_err()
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
            stack = EngineStack.s_StartGated(tmp_path, monkeypatch, gate)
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

    def test_stuck_worker_stops_the_node_workers_when_it_exits(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """KD-026: a stuck stop still releases node workers (and push-to-talk) without a retry."""
        try:
            calls: list[str] = []
            original = AudioPipelineService.m_stop_async_workers

            def record(pipeline: AudioPipelineService) -> int:
                """Record the calling thread, then stop the workers."""
                calls.append(threading.current_thread().name)
                return original(pipeline)

            monkeypatch.setattr(AudioPipelineService, "m_stop_async_workers", record)
            gate = threading.Event()
            stack = EngineStack.s_StartGated(tmp_path, monkeypatch, gate)
            worker = stack.m_engine.m_worker_thread
            assert worker is not None
            try:
                assert stack.m_engine.m_stop().m_is_err()
                assert calls == []
                gate.set()
                worker.join(timeout=EngineCommandTestConstants.WAIT_S)
                assert calls == [AudioEngineConstants.WORKER_THREAD_NAME]
            finally:
                gate.set()
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_reconfigure_retry_after_a_stuck_worker_restarts_audio(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """KD-027: the engine remembers that it was running, so a retry brings audio back."""
        try:
            gate = threading.Event()
            stack = EngineStack.s_StartGated(tmp_path, monkeypatch, gate)
            engine = stack.m_engine
            worker = engine.m_worker_thread
            assert worker is not None
            new_cfg = AudioEngineConfig(m_input_device_index=2)
            try:
                assert engine.m_reconfigure(new_cfg).m_is_err()
                assert engine.m_reconfigure(new_cfg).m_is_err()
                assert engine.m_get_status() == AudioEngineStatus.INPUT_LOST
                gate.set()
                worker.join(timeout=EngineCommandTestConstants.WAIT_S)
                assert engine.m_reconfigure(new_cfg).m_is_ok()
                assert engine.m_is_running()
                assert engine.m_get_config().m_input_device_index == 2
            finally:
                gate.set()
                assert engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_user_stop_after_a_stuck_reconfigure_stays_stopped(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A stop by the user cancels the owed restart: the next reconfigure only stages."""
        try:
            gate = threading.Event()
            stack = EngineStack.s_StartGated(tmp_path, monkeypatch, gate)
            engine = stack.m_engine
            worker = engine.m_worker_thread
            assert worker is not None
            try:
                assert engine.m_reconfigure(AudioEngineConfig(m_input_device_index=2)).m_is_err()
                gate.set()
                worker.join(timeout=EngineCommandTestConstants.WAIT_S)
                assert engine.m_stop().m_is_ok()
                assert engine.m_reconfigure(AudioEngineConfig(m_input_device_index=2)).m_is_ok()
                assert engine.m_get_status() == AudioEngineStatus.STOPPED
            finally:
                gate.set()
                assert engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass
