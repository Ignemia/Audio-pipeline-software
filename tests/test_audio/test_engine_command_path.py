"""Engine single-writer command path and DSP exception guard (Task 12-002B Part 3a)."""

import threading
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from src.api.audio_stream import BrowserAudioStreamService
from src.audio import (
    AudioEngineConfig,
    AudioEngineConstants,
    AudioEngineService,
    DualTrackRecorderService,
)
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer import TelemetryCollectorService
from tests.test_audio.test_engine import MockAudioStreamFactory, MockManagedStream


class EngineCommandTestConstants:
    """Block geometry, timings, and probe-node identifiers."""

    BLOCK: int = 128
    COMMANDS: int = 150
    INJECT_BLOCKS: int = 12
    FAILING_BLOCKS: int = 3
    WAIT_S: float = 5.0
    POLL_S: float = 0.002
    FEED_SLEEP_S: float = 0.0005
    COMMAND_TIMEOUT_S: float = 3.0
    PROBE_ID: str = "comp"
    PROBE_NAME: str = "Probe"
    ERROR_PREFIX: str = "RuntimeError: probe failure"
    ERROR_MESSAGE: str = "probe failure\nsecond line " + "x" * 400
    TONE_HZ: float = 180.0
    TONE_AMP: float = 0.3
    SAMPLE_RATE: int = 48000
    SHORT_JOIN_S: float = 0.05
    GATE_WAIT_S: float = 10.0


class ProbeNode(PassthroughAudioNode):
    """Passthrough node that records overlap with commands and can be told to fail."""

    def __init__(self) -> None:
        super().__init__(
            node_id=EngineCommandTestConstants.PROBE_ID,
            name=EngineCommandTestConstants.PROBE_NAME,
        )
        self.inside: bool = False
        self.fail_remaining: int = 0
        self.processed: int = 0
        self.gate: threading.Event | None = None
        self.entered: threading.Event = threading.Event()

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        self.inside = True
        try:
            if self.gate is not None:
                self.entered.set()
                self.gate.wait(EngineCommandTestConstants.GATE_WAIT_S)
            if self.fail_remaining > 0:
                self.fail_remaining -= 1
                raise RuntimeError(EngineCommandTestConstants.ERROR_MESSAGE)
            self.processed += 1
            return super().m_process_core(audio_buffer)
        finally:
            self.inside = False


class EngineStack:
    """Engine wired to a probe-node graph and an in-memory stream."""

    def __init__(self, tmp_path: Path) -> None:
        graph = AudioGraphService()
        self.probe: ProbeNode = ProbeNode()
        graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
        graph.m_register_node(self.probe)
        graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
        graph.m_replace_edges(
            [
                GraphEdge("input", EngineCommandTestConstants.PROBE_ID),
                GraphEdge(EngineCommandTestConstants.PROBE_ID, "output"),
            ]
        )
        self.factory: MockAudioStreamFactory = MockAudioStreamFactory()
        self.engine: AudioEngineService = AudioEngineService(
            pipeline=AudioPipelineService(graph_service=graph),
            telemetry=TelemetryCollectorService(),
            browser_stream=BrowserAudioStreamService(chunk_frames=256),
            recorder=DualTrackRecorderService(storage_dir=tmp_path),
            stream_factory=self.factory,
            config=AudioEngineConfig(input_device_index=1),
        )

    def stream(self) -> MockManagedStream:
        stream = self.factory.last_stream
        assert stream is not None
        return stream

    def block(self, index: int) -> np.ndarray:
        t = (
            np.arange(EngineCommandTestConstants.BLOCK)
            + index * EngineCommandTestConstants.BLOCK
        ) / EngineCommandTestConstants.SAMPLE_RATE
        tone = EngineCommandTestConstants.TONE_AMP * np.sin(
            2 * np.pi * EngineCommandTestConstants.TONE_HZ * t
        )
        return tone.astype(np.float32).reshape(-1, 1)

    def wait_until(self, predicate: Callable[[], bool]) -> bool:
        deadline = time.monotonic() + EngineCommandTestConstants.WAIT_S
        while time.monotonic() < deadline:
            if predicate():
                return True
            time.sleep(EngineCommandTestConstants.POLL_S)
        return predicate()


class TestEngineCommandPath:
    """Node mutations run on the DSP worker between blocks; stopped engines run them inline."""

    def test_commands_run_on_the_worker_thread_and_never_overlap_a_block(
        self, tmp_path: Path
    ) -> None:
        stack = EngineStack(tmp_path)
        assert stack.engine.m_start().m_is_ok()
        stop = threading.Event()

        def feeder() -> bool:
            idx = 0
            while not stop.is_set():
                stack.stream().inject_samples(stack.block(idx))
                idx += 1
                time.sleep(EngineCommandTestConstants.FEED_SLEEP_S)
            return True

        feed_thread = threading.Thread(target=feeder, daemon=True)
        observed: list[tuple[str, bool]] = []
        try:
            feed_thread.start()
            assert stack.wait_until(lambda: stack.engine.m_get_blocks_processed() > 5)
            before = stack.engine.m_get_blocks_processed()
            for _ in range(EngineCommandTestConstants.COMMANDS):
                res = stack.engine.m_get_command_executor().m_execute(
                    lambda: ServiceResult.s_Ok(
                        (threading.current_thread().name, stack.probe.inside)
                    ),
                    EngineCommandTestConstants.COMMAND_TIMEOUT_S,
                )
                data = res.m_get_data()
                assert res.m_is_ok() and data is not None
                observed.append(data)
            assert stack.engine.m_get_blocks_processed() > before
        finally:
            stop.set()
            feed_thread.join(timeout=EngineCommandTestConstants.WAIT_S)
            assert stack.engine.m_stop().m_is_ok()

        assert len(observed) == EngineCommandTestConstants.COMMANDS
        assert {name for name, _ in observed} == {AudioEngineConstants.WORKER_THREAD_NAME}
        assert [inside for _, inside in observed] == [False] * EngineCommandTestConstants.COMMANDS

    def test_commands_run_while_no_audio_arrives(self, tmp_path: Path) -> None:
        stack = EngineStack(tmp_path)
        assert stack.engine.m_start().m_is_ok()
        try:
            res = stack.engine.m_get_command_executor().m_execute(
                lambda: ServiceResult.s_Ok(threading.current_thread().name),
                EngineCommandTestConstants.COMMAND_TIMEOUT_S,
            )
            assert res.m_get_data() == AudioEngineConstants.WORKER_THREAD_NAME
        finally:
            assert stack.engine.m_stop().m_is_ok()

    def test_commands_run_inline_before_start_and_after_stop(self, tmp_path: Path) -> None:
        stack = EngineStack(tmp_path)
        executor = stack.engine.m_get_command_executor()

        def caller_thread() -> str:
            res = executor.m_execute(lambda: ServiceResult.s_Ok(threading.current_thread().name))
            data = res.m_get_data()
            assert data is not None
            return data

        me = threading.current_thread().name
        assert caller_thread() == me
        assert stack.engine.m_start().m_is_ok()
        assert caller_thread() == AudioEngineConstants.WORKER_THREAD_NAME
        assert stack.engine.m_stop().m_is_ok()
        assert caller_thread() == me


class TestEngineStaleWorkerHandoff:
    """An old worker that outlives the stop() join cannot detach or race its successor."""

    def test_stale_worker_exit_leaves_the_restarted_worker_attached(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            AudioEngineConstants, "STOP_JOIN_TIMEOUT_S", EngineCommandTestConstants.SHORT_JOIN_S
        )
        stack = EngineStack(tmp_path)
        executor = stack.engine.m_command_executor
        gate = threading.Event()
        stack.probe.gate = gate
        assert stack.engine.m_start().m_is_ok()
        old_worker = stack.engine.m_worker_thread
        assert old_worker is not None
        try:
            stack.stream().inject_samples(stack.block(0))
            assert stack.probe.entered.wait(EngineCommandTestConstants.WAIT_S)

            assert stack.engine.m_stop().m_is_ok()
            assert old_worker.is_alive()
            assert executor.m_is_attached() is False

            assert stack.engine.m_start().m_is_ok()
            new_worker = stack.engine.m_worker_thread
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
            assert stack.engine.m_stop().m_is_ok()

    def test_stale_worker_stops_even_though_the_restart_cleared_the_stop_event(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            AudioEngineConstants, "STOP_JOIN_TIMEOUT_S", EngineCommandTestConstants.SHORT_JOIN_S
        )
        stack = EngineStack(tmp_path)
        gate = threading.Event()
        stack.probe.gate = gate
        assert stack.engine.m_start().m_is_ok()
        old_worker = stack.engine.m_worker_thread
        assert old_worker is not None
        try:
            stack.stream().inject_samples(stack.block(0))
            assert stack.probe.entered.wait(EngineCommandTestConstants.WAIT_S)
            assert stack.engine.m_stop().m_is_ok()
            assert stack.engine.m_start().m_is_ok()
            gate.set()
            old_worker.join(timeout=EngineCommandTestConstants.WAIT_S)
            assert not old_worker.is_alive()
        finally:
            gate.set()
            assert stack.engine.m_stop().m_is_ok()


class TestEngineDspExceptionGuard:
    """A node exception skips that block and is counted; it never ends audio."""

    def test_failing_blocks_are_counted_and_audio_resumes(self, tmp_path: Path) -> None:
        stack = EngineStack(tmp_path)
        stack.probe.fail_remaining = EngineCommandTestConstants.FAILING_BLOCKS
        assert stack.engine.m_start().m_is_ok()
        try:
            for idx in range(EngineCommandTestConstants.INJECT_BLOCKS):
                stack.stream().inject_samples(stack.block(idx))
            assert stack.wait_until(
                lambda: stack.engine.m_get_dsp_error_count()
                == EngineCommandTestConstants.FAILING_BLOCKS
                and stack.probe.processed >= 5
            )
            worker = stack.engine.m_worker_thread
            assert worker is not None and worker.is_alive()
            assert (
                stack.engine.m_get_dsp_error_count()
                == EngineCommandTestConstants.FAILING_BLOCKS
            )
            last = stack.engine.m_get_last_dsp_error()
            assert last.startswith(EngineCommandTestConstants.ERROR_PREFIX)
            assert "\n" not in last
            assert len(last) <= AudioEngineConstants.MAX_DSP_ERROR_TEXT_CHARS

            before = stack.probe.processed
            stack.stream().inject_samples(stack.block(EngineCommandTestConstants.INJECT_BLOCKS))
            assert stack.wait_until(lambda: stack.probe.processed > before)
        finally:
            assert stack.engine.m_stop().m_is_ok()

    def test_healthy_engine_reports_no_errors(self, tmp_path: Path) -> None:
        stack = EngineStack(tmp_path)
        assert stack.engine.m_start().m_is_ok()
        try:
            for idx in range(EngineCommandTestConstants.INJECT_BLOCKS):
                stack.stream().inject_samples(stack.block(idx))
            assert stack.wait_until(lambda: stack.probe.processed >= 5)
            assert stack.engine.m_get_dsp_error_count() == 0
            assert stack.engine.m_get_last_dsp_error() == ""
        finally:
            assert stack.engine.m_stop().m_is_ok()
