"""The delay of the filters, counted over the nodes the sound runs through."""

from itertools import pairwise
from unittest.mock import create_autospec

import numpy as np
import pytest

from src.app import NodeDelayEstimator, VoiceDelayReporter
from src.audio import AudioEngineService
from src.dsp_core import AudioNode, ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, GraphEdge
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.denoise import DenoiseParamKeys
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.dsp_nodes.speech_gate import SpeechGateNode
from src.visualizer import TelemetryCollectorService
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.stub_delay_node import StubDelayNode


class TestNodeDelayEstimator:
    """A node counts only while the sound really is held back by it."""

    RATE: int = 48000
    FIRST_SAMPLES: int = 480
    SECOND_SAMPLES: int = 96

    @staticmethod
    def c_Graph(*nodes: AudioNode) -> AudioGraphService:
        """Return input -> nodes -> output, all wired in the given order."""
        try:
            graph = AudioGraphService()
            chain = (
                PassthroughAudioNode("input", "Mic Input"),
                *nodes,
                PassthroughAudioNode("output", "Virtual Output"),
            )
            for node in chain:
                assert graph.m_register_node(node).m_is_ok()
            edges = [
                GraphEdge(source.m_get_node_id(), target.m_get_node_id())
                for source, target in pairwise(chain)
            ]
            assert graph.m_replace_edges(edges).m_is_ok()
            return graph
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Delay(graph: AudioGraphService) -> float:
        """Return the reported delay."""
        try:
            rows = NodeDelayEstimator(graph).m_estimate(None).m_get_data()
            assert rows
            return sum(row.m_get_total_ms() for row in rows)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Trip(node: AudioNode) -> bool:
        """Fail the node until its fault breaker switches it off."""
        try:
            fault = node.m_get_fault_state()
            while not fault.m_is_tripped():
                fault.m_record_failure(RuntimeError("broken"), node.m_get_param_version())
            return True
        except Exception:
            raise
        finally:
            pass

    def test_an_unwired_node_does_not_count(self) -> None:
        """A wire around a card takes its delay out of the number."""
        try:
            first = StubDelayNode(self.FIRST_SAMPLES, "first")
            second = StubDelayNode(self.SECOND_SAMPLES, "second")
            graph = self.c_Graph(first, second)
            assert self.c_Delay(graph) == 12.0

            around = [GraphEdge("input", "second"), GraphEdge("second", "output")]
            assert graph.m_replace_edges(around).m_is_ok()
            assert self.c_Delay(graph) == 2.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize("node_class", [SpeechGateNode, PeakLimiterNode])
    def test_a_tripped_node_still_counts(self, node_class: type[AudioNode]) -> None:
        """Its fault output is as late as its sound was, so the voice stays late (KD-077)."""
        try:
            node = node_class(node_id="held", name="Held", sample_rate=self.RATE)
            graph = self.c_Graph(node)
            before = self.c_Delay(graph)
            assert before > 0.0
            assert self.c_Trip(node)
            assert self.c_Delay(graph) == before
        except Exception:
            raise
        finally:
            pass

    def test_nothing_counts_without_a_complete_path(self) -> None:
        """A broken wire means no voice arrives, so there are no rows."""
        try:
            graph = self.c_Graph(StubDelayNode(self.FIRST_SAMPLES, "first"))
            assert graph.m_replace_edges([GraphEdge("input", "first")]).m_is_ok()
            result = NodeDelayEstimator(graph).m_estimate(1.0)
            assert result.m_is_ok() and result.m_get_data() == ()
        except Exception:
            raise
        finally:
            pass

    def test_plan_read_error_is_returned_not_swallowed(self) -> None:
        """A failing active-plan lookup surfaces as an error instead of 0.0."""
        try:
            graph = create_autospec(AudioGraphService, instance=True)
            graph.m_get_active_plan.side_effect = RuntimeError("plan lock failed")
            estimator = NodeDelayEstimator(graph)
            chain_result = estimator.m_estimate(1.0)
            assert chain_result.m_is_err()
            assert "plan lock failed" in chain_result.m_get_message()

            engine = create_autospec(AudioEngineService, instance=True)
            engine.m_is_running.return_value = True
            telemetry = create_autospec(TelemetryCollectorService, instance=True)
            telemetry.m_get_latest.return_value = ServiceResult.s_Err("", StatusCode.NO_DATA)
            total_result = VoiceDelayReporter(estimator, engine, telemetry).m_get_rows()
            assert total_result.m_is_err()
            assert "plan lock failed" in total_result.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_the_total_is_empty_without_a_complete_path(self) -> None:
        """Buffers and devices do not add up to a delay while the output is silent."""
        try:
            estimator = create_autospec(NodeDelayEstimator, instance=True)
            estimator.m_estimate.return_value = ServiceResult.s_Ok(())
            engine = create_autospec(AudioEngineService, instance=True)
            engine.m_is_running.return_value = True
            telemetry = create_autospec(TelemetryCollectorService, instance=True)
            telemetry.m_get_latest.return_value = ServiceResult.s_Err("", StatusCode.NO_DATA)
            total = VoiceDelayReporter(estimator, engine, telemetry).m_get_rows()
            assert total.m_is_ok() and VoiceDelayReporter.s_SumMs(total.m_get_data() or ()) == 0.0
            engine.m_get_config.assert_not_called()
        except Exception:
            raise
        finally:
            pass

    def test_disabled_node_does_not_count(self) -> None:
        """A bypassed latency-reporting node contributes 0 ms to the chain delay."""
        try:
            first = StubDelayNode(self.FIRST_SAMPLES, "first")
            second = StubDelayNode(self.SECOND_SAMPLES, "second")
            graph = self.c_Graph(first, second)
            assert self.c_Delay(graph) == 12.0
            assert first.m_set_enabled(False)
            assert self.c_Delay(graph) == 2.0
        except Exception:
            raise
        finally:
            pass

    def test_each_node_counts_at_its_own_sample_rate(self) -> None:
        """A node's samples are turned into time at the rate that node runs at."""
        try:
            first = StubDelayNode(self.FIRST_SAMPLES, "first")
            first.m_sample_rate = 96000  # 480 samples at 96 kHz = 5.0 ms
            assert self.c_Delay(self.c_Graph(first)) == 5.0
        except Exception:
            raise
        finally:
            pass

    def test_the_nodes_share_the_computing_time(self) -> None:
        """By their own times, so the rows add up to the time of the block."""
        try:
            slow, fast = StubDelayNode(0, "slow"), StubDelayNode(0, "fast")
            graph = self.c_Graph(slow, fast)
            assert slow.m_get_telemetry().m_update_timing(3_000_000)
            assert fast.m_get_telemetry().m_update_timing(1_000_000)
            rows = NodeDelayEstimator(graph).m_estimate(8.0).m_get_data()
            assert rows is not None and all(row.m_is_measured for row in rows)
            assert [(row.m_node_id, row.m_computing_ms) for row in rows] == [
                ("input", 0.0),
                ("slow", 6.0),
                ("fast", 2.0),
                ("output", 0.0),
            ]
        except Exception:
            raise
        finally:
            pass

    def test_computing_time_goes_to_the_output_without_any_node_time(self) -> None:
        """No node has been timed yet: the rows still add up to the time of the block."""
        try:
            graph = self.c_Graph(StubDelayNode(0, "slow"), StubDelayNode(0, "fast"))
            rows = NodeDelayEstimator(graph).m_estimate(8.0).m_get_data()
            assert rows is not None
            assert [(row.m_node_id, row.m_computing_ms) for row in rows] == [
                ("input", 0.0),
                ("slow", 0.0),
                ("fast", 0.0),
                ("output", 8.0),
            ]
        except Exception:
            raise
        finally:
            pass

    def test_computing_time_stays_whole_with_a_node_switched_off(self) -> None:
        """A node that is off does not take a part of the block's time with it."""
        try:
            slow, fast = StubDelayNode(0, "slow"), StubDelayNode(0, "fast")
            graph = self.c_Graph(slow, fast)
            assert slow.m_get_telemetry().m_update_timing(3_000_000)
            assert fast.m_get_telemetry().m_update_timing(1_000_000)
            assert fast.m_set_enabled(False)
            rows = NodeDelayEstimator(graph).m_estimate(8.0).m_get_data()
            assert rows is not None
            assert sum(row.m_computing_ms for row in rows) == pytest.approx(8.0)
        except Exception:
            raise
        finally:
            pass

    def test_waiting_is_a_part_of_the_reported_delay(self) -> None:
        """AI Denoise waits for a hop and a block, the echo canceller for its queue."""
        try:
            denoise = DenoiseHarness.s_Make(
                FakeDenoiseEngineFactory(FakeDenoiseEngine(core_latency=2400)),
                {DenoiseParamKeys.STABILITY_MS: 20.0},
            )
            DenoiseHarness.s_Run(denoise, np.zeros(1024, np.float32), 512)
            echo = EchoCancellationNode()
            echo.m_process(np.zeros(100, np.float32))
            rows = NodeDelayEstimator(self.c_Graph(denoise, echo)).m_estimate(None).m_get_data()
            assert rows is not None
            _, model, canceller, _ = rows
            assert model.m_own_ms == 70.0
            assert model.m_waiting_ms == pytest.approx((480 + 512) / 48.0)
            assert canceller.m_own_ms == 8.0
            assert canceller.m_waiting_ms == pytest.approx(128 / 48.0)
            for node, row in ((denoise, model), (echo, canceller)):
                delay_ms = node.m_get_latency_samples() / 48.0
                assert row.m_get_total_ms() == pytest.approx(delay_ms)
        except Exception:
            raise
        finally:
            pass
