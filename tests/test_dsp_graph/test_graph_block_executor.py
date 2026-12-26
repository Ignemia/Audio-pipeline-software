"""Branching graphs: separate branches, summed merges, optional ports, untouched plain chains."""

import numpy as np

from src.dsp_core import NodeRegistry, OutputPortRole
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.fork_probe_node import ForkProbeNode
from tests.support.gate_aware_probe_node import GateAwareProbeNode
from tests.support.recording_audio_tap_sink import RecordingAudioTapSink

BLOCK = 256
PORT = OutputPortRole.FORMANT_1


class TestGraphBlockExecutor:
    """FP1-I-01 and FP1-I-02."""

    def __m_service(self, graph: AudioGraphService) -> AudioPipelineService:
        """Wrap a graph in a 48 kHz pipeline."""
        try:
            return AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=BLOCK)
        except Exception:
            raise
        finally:
            pass

    def __m_fork_graph(self, edges: list[GraphEdge]) -> tuple[AudioGraphService, ForkProbeNode]:
        """Register input, fork, two gain nodes and output, then wire them."""
        try:
            graph = AudioGraphService()
            fork = ForkProbeNode()
            for node in (
                DummyGainNode("input", "In", 1.0),
                fork,
                DummyGainNode("double", "Double", 2.0),
                DummyGainNode("triple", "Triple", 3.0),
                DummyGainNode("output", "Out", 1.0),
            ):
                assert graph.m_register_node(node).m_is_ok()
            result = graph.m_replace_edges(edges)
            assert result.m_is_ok(), result.m_get_message()
            return graph, fork
        except Exception:
            raise
        finally:
            pass

    def test_serial_graph_is_byte_identical(self) -> None:
        """A plain chain of the real nodes equals running the nodes one after another."""
        try:
            chain = ("input", "gate", "aec", "hpf", "speech_gate", "limiter", "comp", "output")
            nodes = {}
            graph = AudioGraphService()
            for registry_owner in (nodes, graph):
                registry = NodeRegistry()
                assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
                for node_id in chain:
                    node = registry.m_create(node_id, 48000).m_get_data()
                    assert node is not None
                    if registry_owner is graph:
                        assert graph.m_register_node(node).m_is_ok()
                    else:
                        nodes[node_id] = node
            edges = [GraphEdge(a, b) for a, b in zip(chain, chain[1:], strict=False)]
            assert graph.m_replace_edges(edges).m_is_ok()
            assert graph.m_get_active_plan().m_is_serial()
            service = self.__m_service(graph)
            rng = np.random.default_rng(0)
            for _ in range(40):
                block = (0.1 * rng.standard_normal(BLOCK)).astype(np.float32)
                expected = block
                for node_id in chain:
                    expected = nodes[node_id].m_process(expected)
                actual = service.m_process_block(block).m_get_master_buffer()
                assert np.array_equal(actual, expected)
        except Exception:
            raise
        finally:
            pass

    def test_branches_are_separate_and_summed(self) -> None:
        """Main goes through x2, the optional port through x3; the output gets their sum."""
        try:
            graph, fork = self.__m_fork_graph(
                [
                    GraphEdge("input", "fork"),
                    GraphEdge("fork", "double"),
                    GraphEdge("fork", "triple", source_port=PORT),
                    GraphEdge("double", "output"),
                    GraphEdge("triple", "output"),
                ]
            )
            assert not graph.m_get_active_plan().m_is_serial()
            service = self.__m_service(graph)
            sink = RecordingAudioTapSink(armed=True)
            assert service.m_add_tap_sink(sink)
            signal = np.linspace(-0.01, 0.01, BLOCK, dtype=np.float32)
            before = signal.copy()
            out = service.m_process_block(signal).m_get_master_buffer()
            assert np.allclose(out, signal * (2.0 + 3.0 * ForkProbeNode.PORT_GAIN), atol=1e-6)
            assert np.array_equal(signal, before)
            assert fork.m_active_ports == frozenset({PORT})
            assert {name for name, _ in sink.m_offers} >= {"raw", "double", "triple", "output"}
        except Exception:
            raise
        finally:
            pass

    def test_a_branching_graph_forgets_the_last_gate_report(self) -> None:
        """A node that rests behind a silent gate must not stay asleep once streams branch."""
        try:
            graph, _ = self.__m_fork_graph(
                [GraphEdge("input", "fork"), GraphEdge("fork", "output")]
            )
            probe = GateAwareProbeNode("probe")
            assert graph.m_register_node(probe).m_is_ok()
            wired = graph.m_replace_edges(
                [
                    GraphEdge("input", "probe"),
                    GraphEdge("input", "double"),
                    GraphEdge("probe", "output"),
                    GraphEdge("double", "output"),
                ]
            )
            assert wired.m_is_ok()
            self.__m_service(graph).m_process_block(np.zeros(BLOCK, dtype=np.float32))
            assert probe.m_report == (False, False, 0)
        except Exception:
            raise
        finally:
            pass

    def test_only_the_optional_port_reaches_the_output(self) -> None:
        """A cable from the optional port alone carries that stream, not the main one."""
        try:
            graph, _ = self.__m_fork_graph(
                [GraphEdge("input", "fork"), GraphEdge("fork", "output", source_port=PORT)]
            )
            signal = np.full(BLOCK, 0.01, dtype=np.float32)
            out = self.__m_service(graph).m_process_block(signal).m_get_master_buffer()
            assert np.allclose(out, 0.1, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_ports_are_switched_off_when_their_cable_is_removed(self) -> None:
        """Back to a plain chain: the port is inactive and the main stream is unchanged."""
        try:
            graph, fork = self.__m_fork_graph(
                [GraphEdge("input", "fork"), GraphEdge("fork", "output", source_port=PORT)]
            )
            service = self.__m_service(graph)
            signal = np.full(BLOCK, 0.01, dtype=np.float32)
            service.m_process_block(signal)
            edges = [GraphEdge("input", "fork"), GraphEdge("fork", "output")]
            assert graph.m_replace_edges(edges).m_is_ok()
            out = service.m_process_block(signal).m_get_master_buffer()
            assert np.array_equal(out, signal)
            assert fork.m_active_ports == frozenset()
        except Exception:
            raise
        finally:
            pass

    def test_block_size_may_grow(self) -> None:
        """A larger block than prepared still gives the full sum."""
        try:
            graph, _ = self.__m_fork_graph(
                [
                    GraphEdge("input", "double"),
                    GraphEdge("input", "triple"),
                    GraphEdge("double", "output"),
                    GraphEdge("triple", "output"),
                ]
            )
            service = self.__m_service(graph)
            for size in (64, 4096, 128):
                signal = np.full(size, 0.01, dtype=np.float32)
                out = service.m_process_block(signal).m_get_master_buffer()
                assert out.shape[0] == size
                assert np.allclose(out, 0.05, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_a_port_the_node_does_not_have_is_rejected(self) -> None:
        """Unknown ports are refused and the previous wiring stays active."""
        try:
            edges = [GraphEdge("input", "fork"), GraphEdge("fork", "output")]
            graph, _ = self.__m_fork_graph(edges)
            for bad in (
                GraphEdge("double", "output", source_port=PORT),
                GraphEdge("fork", "output", source_port=OutputPortRole.FORMANT_3),
            ):
                assert graph.m_replace_edges([*edges, bad]).m_is_err()
            assert graph.m_get_edges() == edges
        except Exception:
            raise
        finally:
            pass

    def test_real_nodes_never_change_their_input_buffer(self) -> None:
        """Branches share one buffer, so no node may write into what it is given."""
        try:
            registry = NodeRegistry()
            assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
            rng = np.random.default_rng(1)
            for entry in DefaultNodeCatalog.s_Entries():
                node = registry.m_create(entry.m_meta.m_node_id, 48000).m_get_data()
                assert node is not None
                for _ in range(12):
                    block = (0.3 * rng.standard_normal(BLOCK)).astype(np.float32)
                    before = block.copy()
                    node.m_process(block)
                    assert np.array_equal(block, before), entry.m_meta.m_node_id
        except Exception:
            raise
        finally:
            pass
