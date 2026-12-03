"""Node fault containment: fail-over output, circuit breaker, half-open re-arm (M12 review #10)."""

import numpy as np
import pytest

from src.dsp_core import NodeFaultConstants, NodeFaultState
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.passthrough import PassthroughAudioNode


class FaultTestConstants:
    """Block geometry and probe identifiers."""

    BLOCK: int = 128
    LIMIT: int = NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT
    PROBE_ID: str = "comp"
    PROBE_NAME: str = "Probe"
    ERROR_TEXT: str = "boom\nsecond line " + "x" * 400
    LOUD: float = 3.0
    FULL_SCALE: float = 1.0
    PARAM_KEY: str = "trim"
    PARAM_VALUE: float = 1.0
    TONE: float = 0.25
    LIMITER_BLOCKS: int = 3


class FailingNode(PassthroughAudioNode):
    """Passthrough node that raises while `broken` is set and counts real executions."""

    def __init__(self) -> None:
        super().__init__(
            node_id=FaultTestConstants.PROBE_ID,
            name=FaultTestConstants.PROBE_NAME,
        )
        self.broken: bool = True
        self.calls: int = 0

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        self.calls += 1
        if self.broken:
            raise RuntimeError(FaultTestConstants.ERROR_TEXT)
        return super()._process_core(audio_buffer)


class FaultBlocks:
    """Input block factory."""

    @staticmethod
    def tone() -> np.ndarray:
        return np.full(FaultTestConstants.BLOCK, FaultTestConstants.TONE, dtype=np.float32)


class TestNodeFaultState:
    """The breaker alone."""

    def test_trips_at_limit_and_counts_totals(self) -> None:
        state = NodeFaultState(limit=3)
        exc = ValueError("x")
        assert state.record_failure(exc, 1) is False
        assert state.record_failure(exc, 1) is False
        assert state.record_failure(exc, 1) is True
        assert state.is_tripped() and state.get_total_failures() == 3
        assert state.is_bypassing(1) is True

    def test_success_resets_the_consecutive_run(self) -> None:
        state = NodeFaultState(limit=3)
        state.record_failure(ValueError("x"), 1)
        state.record_failure(ValueError("x"), 1)
        state.record_success()
        assert state.get_consecutive_failures() == 0
        assert state.record_failure(ValueError("x"), 1) is False
        assert not state.is_tripped() and state.get_total_failures() == 3

    def test_param_version_change_rearms_half_open(self) -> None:
        state = NodeFaultState(limit=3)
        for _ in range(3):
            state.record_failure(ValueError("x"), 1)
        assert state.is_bypassing(1) is True
        assert state.is_bypassing(2) is False
        assert state.record_failure(ValueError("x"), 2) is True
        assert state.is_bypassing(2) is True

    def test_error_text_is_one_bounded_line(self) -> None:
        state = NodeFaultState()
        state.record_failure(RuntimeError(FaultTestConstants.ERROR_TEXT), 0)
        text = state.get_last_error()
        assert text.startswith("RuntimeError: boom second line")
        assert "\n" not in text and len(text) <= NodeFaultConstants.MAX_ERROR_TEXT_CHARS
        assert state.to_dict("n")[NodeFaultConstants.KEY_NODE_ID] == "n"


class TestAudioNodeContainment:
    """AudioNode.process never raises and degrades per block, then per node."""

    def test_failing_block_passes_input_through_instead_of_raising(self) -> None:
        node = FailingNode()
        block = FaultBlocks.tone()
        out = node.process(block)
        np.testing.assert_array_equal(out, block)
        assert node.get_fault_state().get_total_failures() == 1
        assert node.get_telemetry().is_bypassed()

    def test_trips_then_skips_core_until_params_change(self) -> None:
        node = FailingNode()
        block = FaultBlocks.tone()
        for _ in range(FaultTestConstants.LIMIT + 5):
            np.testing.assert_array_equal(node.process(block), block)
        assert node.get_fault_state().is_tripped()
        assert node.calls == FaultTestConstants.LIMIT
        assert node.get_fault_state().get_total_failures() == FaultTestConstants.LIMIT

        node.broken = False
        node.process(block)
        assert node.calls == FaultTestConstants.LIMIT  # still bypassed, no parameter change

        assert node.set_parameter(FaultTestConstants.PARAM_KEY, FaultTestConstants.PARAM_VALUE)
        node.process(block)
        assert node.calls == FaultTestConstants.LIMIT + 1
        assert not node.get_fault_state().is_tripped()
        assert not node.get_telemetry().is_bypassed()

    def test_half_open_trial_failure_retrips_immediately(self) -> None:
        node = FailingNode()
        block = FaultBlocks.tone()
        for _ in range(FaultTestConstants.LIMIT):
            node.process(block)
        assert node.get_fault_state().is_tripped()
        node.set_enabled(True)  # version bump re-arms
        node.process(block)
        assert node.get_fault_state().is_tripped()
        assert node.calls == FaultTestConstants.LIMIT + 1

    def test_reset_closes_the_breaker(self) -> None:
        node = FailingNode()
        for _ in range(FaultTestConstants.LIMIT):
            node.process(FaultBlocks.tone())
        node.broken = False
        assert node.reset()
        node.process(FaultBlocks.tone())
        assert not node.get_fault_state().is_tripped()
        assert node.get_fault_state().get_consecutive_failures() == 0

    def test_disabled_node_never_reaches_the_breaker(self) -> None:
        node = FailingNode()
        node.set_enabled(False)
        node.process(FaultBlocks.tone())
        assert node.calls == 0 and node.get_fault_state().get_total_failures() == 0


class TestLimiterFailSafe:
    """A faulted limiter must clamp, never pass unprotected peaks or NaN."""

    def test_faulted_limiter_output_is_finite_and_within_full_scale(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        node = PeakLimiterNode()

        def explode(_buf: np.ndarray, _n: int) -> bool:
            raise RuntimeError(FaultTestConstants.ERROR_TEXT)

        monkeypatch.setattr(node._safety_limiter, "process_inplace", explode)
        loud = np.full(FaultTestConstants.BLOCK, FaultTestConstants.LOUD, dtype=np.float32)
        loud[0] = np.nan
        loud[1] = -np.inf
        for _ in range(FaultTestConstants.LIMITER_BLOCKS):
            out = node.process(loud)
            assert out.shape == loud.shape and out.dtype == loud.dtype
            assert bool(np.all(np.isfinite(out)))
            assert float(np.max(np.abs(out))) <= FaultTestConstants.FULL_SCALE
        assert node.get_fault_state().get_total_failures() == FaultTestConstants.LIMITER_BLOCKS


class TestPipelineFaultSummary:
    """The pipeline keeps flowing and reports faulted nodes."""

    def test_pipeline_block_survives_a_failing_node_and_summarises_it(self) -> None:
        graph = AudioGraphService()
        probe = FailingNode()
        graph.register_node(PassthroughAudioNode("input", "Mic Input"))
        graph.register_node(probe)
        graph.register_node(PassthroughAudioNode("output", "Virtual Output"))
        graph.replace_edges(
            [GraphEdge("input", FaultTestConstants.PROBE_ID), GraphEdge("comp", "output")]
        )
        pipeline = AudioPipelineService(graph_service=graph)
        block = FaultBlocks.tone()
        for _ in range(FaultTestConstants.LIMIT + 2):
            out = pipeline.process_block(block)
            np.testing.assert_allclose(out.get_monitor_buffer(), block)

        summary = pipeline.build_fault_summary()
        assert summary.get_total_failures() == FaultTestConstants.LIMIT
        assert summary.get_bypassed_ids() == (FaultTestConstants.PROBE_ID,)
        assert summary.get_failing_ids() == (FaultTestConstants.PROBE_ID,)
        assert summary.get_last_error().startswith("RuntimeError: boom")

        probe.broken = False
        assert pipeline.reset_all_nodes()
        pipeline.process_block(block)
        cleared = pipeline.build_fault_summary()
        assert cleared.get_bypassed_ids() == () and cleared.get_failing_ids() == ()
        assert cleared.get_total_failures() == FaultTestConstants.LIMIT
