"""The delay of the filters, counted over the nodes the sound runs through."""

from itertools import pairwise
from unittest.mock import create_autospec

from src.app import ChainDelayReporter, VoiceDelayReporter
from src.audio import AudioEngineService
from src.config import PipelineStateStoreService
from src.dsp_core import AudioNode, ServiceResult
from src.dsp_graph import AudioGraphService, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.dsp_nodes.speech_gate import SpeechGateNode
from src.visualizer import TelemetryCollectorService
from tests.support.stub_delay_node import StubDelayNode


class TestChainDelayReporter:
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

    @classmethod
    def c_Delay(cls, graph: AudioGraphService) -> float:
        """Return the reported delay; the settings still list every node as in use."""
        try:
            store = create_autospec(PipelineStateStoreService, instance=True)
            document = store.m_get_document_snapshot.return_value
            document.m_get_active_nodes.return_value = [
                node.m_get_node_id() for node in graph.m_get_all_nodes()
            ]
            settings = document.m_get_global_settings.return_value
            settings.m_get_sample_rate.return_value = cls.RATE
            delay_ms = ChainDelayReporter(graph, store).m_get_delay_ms().m_get_data()
            assert delay_ms is not None
            return delay_ms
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
                fault.m_record_failure(RuntimeError("broken"), node.m_param_version)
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

    def test_a_tripped_node_does_not_count(self) -> None:
        """The breaker passes the sound on undelayed."""
        try:
            first = StubDelayNode(self.FIRST_SAMPLES, "first")
            second = StubDelayNode(self.SECOND_SAMPLES, "second")
            graph = self.c_Graph(first, second)
            assert self.c_Trip(first)
            assert self.c_Delay(graph) == 2.0
        except Exception:
            raise
        finally:
            pass

    def test_a_tripped_speech_gate_still_counts(self) -> None:
        """Its fault output stays in the lookahead line, so the voice stays late."""
        try:
            gate = SpeechGateNode(sample_rate=self.RATE)
            graph = self.c_Graph(gate)
            before = self.c_Delay(graph)
            assert before > 0.0
            assert self.c_Trip(gate)
            assert self.c_Delay(graph) == before
        except Exception:
            raise
        finally:
            pass

    def test_nothing_counts_without_a_complete_path(self) -> None:
        """A broken wire means no voice arrives, so m_get_delay_ms returns OK with None."""
        try:
            graph = self.c_Graph(StubDelayNode(self.FIRST_SAMPLES, "first"))
            assert graph.m_replace_edges([GraphEdge("input", "first")]).m_is_ok()
            store = create_autospec(PipelineStateStoreService, instance=True)
            result = ChainDelayReporter(graph, store).m_get_delay_ms()
            assert result.m_is_ok() and result.m_get_data() is None
        except Exception:
            raise
        finally:
            pass

    def test_plan_read_error_is_returned_not_swallowed(self) -> None:
        """A failing active-plan lookup surfaces as an error instead of 0.0."""
        try:
            graph = create_autospec(AudioGraphService, instance=True)
            graph.m_get_active_plan.side_effect = RuntimeError("plan lock failed")
            store = create_autospec(PipelineStateStoreService, instance=True)
            chain_reporter = ChainDelayReporter(graph, store)
            chain_result = chain_reporter.m_get_delay_ms()
            assert chain_result.m_is_err()
            assert "plan lock failed" in chain_result.m_get_message()

            engine = create_autospec(AudioEngineService, instance=True)
            engine.m_is_running.return_value = True
            telemetry = create_autospec(TelemetryCollectorService, instance=True)
            total_result = VoiceDelayReporter(chain_reporter, engine, telemetry).m_get_total_ms()
            assert total_result.m_is_err()
            assert "plan lock failed" in total_result.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_the_total_is_empty_without_a_complete_path(self) -> None:
        """Buffers and devices do not add up to a delay while the output is silent."""
        try:
            chain = create_autospec(ChainDelayReporter, instance=True)
            chain.m_get_delay_ms.return_value = ServiceResult.s_Ok(None)
            engine = create_autospec(AudioEngineService, instance=True)
            engine.m_is_running.return_value = True
            telemetry = create_autospec(TelemetryCollectorService, instance=True)
            total = VoiceDelayReporter(chain, engine, telemetry).m_get_total_ms()
            assert total.m_is_ok() and total.m_get_data() == 0.0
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

    def test_prefers_node_sample_rate_and_guards_non_positive_rates(self) -> None:
        """Each node uses its own live sample rate; non-positive rates fall back safely."""
        try:
            first = StubDelayNode(self.FIRST_SAMPLES, "first")
            first.m_sample_rate = 96000  # 480 samples at 96 kHz = 5.0 ms
            graph = self.c_Graph(first)
            assert self.c_Delay(graph) == 5.0

            first.m_sample_rate = 0
            store = create_autospec(PipelineStateStoreService, instance=True)
            document = store.m_get_document_snapshot.return_value
            settings = document.m_get_global_settings.return_value
            settings.m_get_sample_rate.return_value = -48000
            result = ChainDelayReporter(graph, store).m_get_delay_ms()
            assert result.m_is_ok()
            assert result.m_get_data() == 10.0  # 480 samples at 48 kHz fallback
        except Exception:
            raise
        finally:
            pass
