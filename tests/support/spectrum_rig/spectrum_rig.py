"""A real pipeline with an "eq" node, the spectrum tap and analyzer, driven on simulated time."""

from itertools import pairwise

import numpy as np

from src.dsp_core import AudioNode
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.visualizer.spectrum_analyzer_service import SpectrumAnalyzerService
from src.visualizer.spectrum_frame import SpectrumFrame
from src.visualizer.spectrum_tap import SpectrumTap
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.virtual_clock import VirtualClock


class SpectrumRig:
    """Builds input -> eq -> output and feeds it block by block while time passes."""

    FRAME_S: float = 1.0 / 30.0

    def __init__(
        self,
        eq_node: AudioNode | None = None,
        rate: int = 48000,
        block: int = 480,
        in_chain: bool = True,
        pipeline: AudioPipelineService | None = None,
    ) -> None:
        """Wire the graph; without eq_node a unity gain stands in under the id "eq".

        A given pipeline is used as it is; it has to contain its own "eq" node.
        """
        try:
            self.m_rate: int = rate
            self.m_block: int = block
            self.m_eq: AudioNode = eq_node or DummyGainNode("eq", "Eq", 1.0)
            if pipeline is None:
                graph = AudioGraphService()
                graph.m_register_node(DummyGainNode("input", "In", 1.0))
                graph.m_register_node(self.m_eq)
                graph.m_register_node(DummyGainNode("output", "Out", 1.0))
                path = ["input", "eq", "output"] if in_chain else ["input", "output"]
                graph.m_replace_edges([GraphEdge(a, b) for a, b in pairwise(path)])
                pipeline = AudioPipelineService(graph, rate, block)
            self.m_pipeline: AudioPipelineService = pipeline
            assert self.m_pipeline.m_update_sample_rate(rate).m_is_ok()
            self.m_clock: VirtualClock = VirtualClock(100.0)
            self.m_tap: SpectrumTap = SpectrumTap()
            assert self.m_pipeline.m_add_tap_sink(self.m_tap)
            self.m_service: SpectrumAnalyzerService = SpectrumAnalyzerService(
                self.m_tap, self.m_read_rate, self.m_clock.m_now
            )
            self.__m_next_frame_s: float = 100.0 + self.FRAME_S
        except Exception:
            raise
        finally:
            pass

    def m_read_rate(self) -> int:
        """Return the current sample rate, as the analyzer reads it."""
        try:
            return self.m_rate
        except Exception:
            raise
        finally:
            pass

    def m_process(self, signal: np.ndarray) -> int:
        """Run signal through the pipeline without taking pictures; return the block count."""
        try:
            count = 0
            for start in range(0, signal.shape[0] - self.m_block + 1, self.m_block):
                self.m_pipeline.m_process_block(signal[start : start + self.m_block])
                self.m_clock.m_set(self.m_clock.m_now() + self.m_block / self.m_rate)
                count += 1
            return count
        except Exception:
            raise
        finally:
            pass

    def m_frame(self) -> SpectrumFrame:
        """Take one picture now."""
        try:
            frame = self.m_service.m_next_frame()
            assert frame is not None
            return frame
        except Exception:
            raise
        finally:
            pass

    def m_play(self, signal: np.ndarray) -> list[SpectrumFrame]:
        """Feed signal in real (simulated) time and take 30 pictures a second."""
        try:
            frames: list[SpectrumFrame] = []
            block_s = self.m_block / self.m_rate
            self.__m_next_frame_s = max(self.__m_next_frame_s, self.m_clock.m_now())
            for start in range(0, signal.shape[0] - self.m_block + 1, self.m_block):
                due_s = self.m_clock.m_now() + block_s
                while self.__m_next_frame_s < due_s:
                    self.m_clock.m_set(self.__m_next_frame_s)
                    frames.append(self.m_frame())
                    self.__m_next_frame_s += self.FRAME_S
                self.m_clock.m_set(due_s)
                self.m_pipeline.m_process_block(signal[start : start + self.m_block])
            return frames
        except Exception:
            raise
        finally:
            pass

    def m_idle(self, seconds: float) -> list[SpectrumFrame]:
        """Let time pass without audio and keep taking pictures."""
        try:
            frames: list[SpectrumFrame] = []
            end_s = self.m_clock.m_now() + seconds
            while self.m_clock.m_now() < end_s - 1e-9:
                self.m_clock.m_set(min(end_s, self.m_clock.m_now() + self.FRAME_S))
                frames.append(self.m_frame())
            return frames
        except Exception:
            raise
        finally:
            pass
