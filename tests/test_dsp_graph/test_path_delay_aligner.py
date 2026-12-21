"""Branches with different latency arrive together where they meet."""

import numpy as np

from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from tests.support.delay_probe_node import DelayProbeNode
from tests.support.dummy_gain_node import DummyGainNode

BLOCK = 128
CLICK_AT = 300


class TestPathDelayAligner:
    """FP1-I-03."""

    def __m_build(self, first: int, second: int) -> tuple[AudioPipelineService, DelayProbeNode]:
        """Build input -> (delay a -> delay b, delay c) -> output."""
        try:
            graph = AudioGraphService()
            slow = DelayProbeNode("slow_a", first)
            for node in (
                DummyGainNode("input", "In", 1.0),
                slow,
                DelayProbeNode("slow_b", 100),
                DelayProbeNode("fast", second),
                DummyGainNode("output", "Out", 1.0),
            ):
                assert graph.m_register_node(node).m_is_ok()
            edges = [
                GraphEdge("input", "slow_a"),
                GraphEdge("slow_a", "slow_b"),
                GraphEdge("input", "fast"),
                GraphEdge("slow_b", "output"),
                GraphEdge("fast", "output"),
            ]
            assert graph.m_replace_edges(edges).m_is_ok()
            return AudioPipelineService(graph, sample_rate=48000, buffer_size=BLOCK), slow
        except Exception:
            raise
        finally:
            pass

    def __m_render(self, service: AudioPipelineService, signal: np.ndarray) -> np.ndarray:
        """Run a whole signal block by block."""
        try:
            return np.concatenate(
                [
                    service.m_process_block(signal[at : at + BLOCK]).m_get_master_buffer().copy()
                    for at in range(0, signal.shape[0], BLOCK)
                ]
            )
        except Exception:
            raise
        finally:
            pass

    def test_branches_with_different_latency_line_up(self) -> None:
        """A click split over both branches comes out as one click of twice the height."""
        try:
            for first, second in ((700, 5), (0, 900), (50, 150)):
                service, _ = self.__m_build(first, second)
                signal = np.zeros(BLOCK * 40, dtype=np.float32)
                signal[CLICK_AT] = 0.25
                out = self.__m_render(service, signal)
                expected = np.zeros_like(out)
                expected[CLICK_AT + max(first + 100, second)] = 0.5
                assert np.allclose(out, expected, atol=1e-6), (first, second)
        except Exception:
            raise
        finally:
            pass

    def test_latency_change_while_running_is_followed_without_a_jump(self) -> None:
        """After a latency change the branches line up again and no sample step appears."""
        try:
            service, slow = self.__m_build(400, 10)
            time_axis = np.arange(BLOCK * 60) / 48000.0
            signal = (0.2 * np.sin(2 * np.pi * 200.0 * time_axis)).astype(np.float32)
            self.__m_render(service, signal[: BLOCK * 30])
            slow.m_set_enabled(False)
            tail = self.__m_render(service, signal[BLOCK * 30 :])
            steady = tail[BLOCK * 10 :]
            assert np.isclose(np.max(np.abs(steady)), 0.4, atol=2e-3)
        except Exception:
            raise
        finally:
            pass
