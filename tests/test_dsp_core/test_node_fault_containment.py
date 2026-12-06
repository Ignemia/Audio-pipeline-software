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

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        self.calls += 1
        if self.broken:
            raise RuntimeError(FaultTestConstants.ERROR_TEXT)
        return super().m_process_core(audio_buffer)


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
        assert state.m_record_failure(exc, 1) is False
        assert state.m_record_failure(exc, 1) is False
        assert state.m_record_failure(exc, 1) is True
        assert state.m_is_tripped() and state.m_get_total_failures() == 3
        assert state.m_is_bypassing(1) is True

    def test_success_resets_the_consecutive_run(self) -> None:
        state = NodeFaultState(limit=3)
        state.m_record_failure(ValueError("x"), 1)
        state.m_record_failure(ValueError("x"), 1)
        state.m_record_success()
        assert state.m_get_consecutive_failures() == 0
        assert state.m_record_failure(ValueError("x"), 1) is False
        assert not state.m_is_tripped() and state.m_get_total_failures() == 3

    def test_param_version_change_rearms_half_open(self) -> None:
        state = NodeFaultState(limit=3)
        for _ in range(3):
            state.m_record_failure(ValueError("x"), 1)
        assert state.m_is_bypassing(1) is True
        assert state.m_is_bypassing(2) is False
        assert state.m_record_failure(ValueError("x"), 2) is True
        assert state.m_is_bypassing(2) is True

    def test_error_text_is_one_bounded_line(self) -> None:
        state = NodeFaultState()
        state.m_record_failure(RuntimeError(FaultTestConstants.ERROR_TEXT), 0)
        text = state.m_get_last_error()
        assert text.startswith("RuntimeError: boom second line")
        assert "\n" not in text and len(text) <= NodeFaultConstants.MAX_ERROR_TEXT_CHARS
        assert state.m_to_dict("n")[NodeFaultConstants.KEY_NODE_ID] == "n"


class TestAudioNodeContainment:
    """AudioNode.process never raises and degrades per block, then per node."""

    def test_failing_block_passes_input_through_instead_of_raising(self) -> None:
        node = FailingNode()
        block = FaultBlocks.tone()
        out = node.m_process(block)
        np.testing.assert_array_equal(out, block)
        assert node.m_get_fault_state().m_get_total_failures() == 1
        assert node.m_get_telemetry().m_is_bypassed()

    def test_trips_then_skips_core_until_params_change(self) -> None:
        node = FailingNode()
        block = FaultBlocks.tone()
        for _ in range(FaultTestConstants.LIMIT + 5):
            np.testing.assert_array_equal(node.m_process(block), block)
        assert node.m_get_fault_state().m_is_tripped()
        assert node.calls == FaultTestConstants.LIMIT
        assert node.m_get_fault_state().m_get_total_failures() == FaultTestConstants.LIMIT

        node.broken = False
        node.m_process(block)
        assert node.calls == FaultTestConstants.LIMIT  # still bypassed, no parameter change

        assert node.m_set_parameter(FaultTestConstants.PARAM_KEY, FaultTestConstants.PARAM_VALUE)
        node.m_process(block)
        assert node.calls == FaultTestConstants.LIMIT + 1
        assert not node.m_get_fault_state().m_is_tripped()
        assert not node.m_get_telemetry().m_is_bypassed()

    def test_half_open_trial_failure_retrips_immediately(self) -> None:
        node = FailingNode()
        block = FaultBlocks.tone()
        for _ in range(FaultTestConstants.LIMIT):
            node.m_process(block)
        assert node.m_get_fault_state().m_is_tripped()
        node.m_set_enabled(True)  # version bump re-arms
        node.m_process(block)
        assert node.m_get_fault_state().m_is_tripped()
        assert node.calls == FaultTestConstants.LIMIT + 1

    def test_reset_closes_the_breaker(self) -> None:
        node = FailingNode()
        for _ in range(FaultTestConstants.LIMIT):
            node.m_process(FaultBlocks.tone())
        node.broken = False
        assert node.m_reset()
        node.m_process(FaultBlocks.tone())
        assert not node.m_get_fault_state().m_is_tripped()
        assert node.m_get_fault_state().m_get_consecutive_failures() == 0

    def test_disabled_node_never_reaches_the_breaker(self) -> None:
        node = FailingNode()
        node.m_set_enabled(False)
        node.m_process(FaultBlocks.tone())
        assert node.calls == 0 and node.m_get_fault_state().m_get_total_failures() == 0


class TestLimiterFailSafe:
    """A faulted limiter must clamp, never pass unprotected peaks or NaN."""

    def test_faulted_limiter_output_is_finite_and_within_full_scale(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        node = PeakLimiterNode()

        def explode(_buf: np.ndarray, _n: int) -> bool:
            raise RuntimeError(FaultTestConstants.ERROR_TEXT)

        monkeypatch.setattr(node.m_get_safety_limiter(), "m_process_inplace", explode)
        loud = np.full(FaultTestConstants.BLOCK, FaultTestConstants.LOUD, dtype=np.float32)
        loud[0] = np.nan
        loud[1] = -np.inf
        for _ in range(FaultTestConstants.LIMITER_BLOCKS):
            out = node.m_process(loud)
            assert out.shape == loud.shape and out.dtype == loud.dtype
            assert bool(np.all(np.isfinite(out)))
            assert float(np.max(np.abs(out))) <= FaultTestConstants.FULL_SCALE
        assert node.m_get_fault_state().m_get_total_failures() == FaultTestConstants.LIMITER_BLOCKS


class TestPipelineFaultSummary:
    """The pipeline keeps flowing and reports faulted nodes."""

    def test_pipeline_block_survives_a_failing_node_and_summarises_it(self) -> None:
        graph = AudioGraphService()
        probe = FailingNode()
        graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
        graph.m_register_node(probe)
        graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
        graph.m_replace_edges(
            [GraphEdge("input", FaultTestConstants.PROBE_ID), GraphEdge("comp", "output")]
        )
        pipeline = AudioPipelineService(graph_service=graph)
        block = FaultBlocks.tone()
        for _ in range(FaultTestConstants.LIMIT + 2):
            out = pipeline.m_process_block(block)
            np.testing.assert_allclose(out.m_get_monitor_buffer(), block)

        summary = pipeline.m_build_fault_summary()
        assert summary.m_get_total_failures() == FaultTestConstants.LIMIT
        assert summary.m_get_bypassed_ids() == (FaultTestConstants.PROBE_ID,)
        assert summary.m_get_failing_ids() == (FaultTestConstants.PROBE_ID,)
        assert summary.m_get_last_error().startswith("RuntimeError: boom")

        probe.broken = False
        assert pipeline.m_reset_all_nodes()
        pipeline.m_process_block(block)
        cleared = pipeline.m_build_fault_summary()
        assert cleared.m_get_bypassed_ids() == () and cleared.m_get_failing_ids() == ()
        assert cleared.m_get_total_failures() == FaultTestConstants.LIMIT
