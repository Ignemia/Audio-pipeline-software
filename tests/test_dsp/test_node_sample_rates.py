"""Compressor, limiter, mic input and output at other sample rates than 48 kHz."""

import numpy as np
import pytest

from src.dsp_core import AudioNode, ILatencyReportingNode, NodeConfigMode
from src.dsp_math import DspUnitConverter, TruePeakOversampler
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode

BLOCK = 128
START_RATE = 48000
CEILING_DB = -6.0
NodeKind = type[CompressorNode | PeakLimiterNode | MicInputNode | VirtualOutputNode]
SETTINGS: dict[NodeKind, dict[str, object]] = {
    CompressorNode: {"thresh": -30.0, "ratio": 4.0, "lookahead": 2.0},
    PeakLimiterNode: {"ceiling": CEILING_DB},
    MicInputNode: {"trim": 6.0, "dcBlock": True},
    VirtualOutputNode: {"gain": 6.0, "outputCap": CEILING_DB},
}


class TestNodeSampleRates:
    """A node whose rate changed behaves like one built at that rate."""

    @staticmethod
    def c_Signal(rate: int) -> np.ndarray:
        """Half a second of noise on an offset, quiet first and then far too loud."""
        try:
            noise = np.random.default_rng(12).uniform(-1.0, 1.0, rate // 2) + 0.1
            noise[: rate // 4] *= 0.1
            noise[rate // 4 :] *= 1.5
            return noise.astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Node(kind: NodeKind, rate: int) -> AudioNode:
        """A node of this kind with its settings, in advanced mode."""
        try:
            node = kind(sample_rate=rate)
            node.m_set_config_mode(NodeConfigMode.ADVANCED)
            for key, value in SETTINGS[kind].items():
                assert node.m_set_parameter(key, value).m_is_ok(), key
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Run(node: AudioNode, signal: np.ndarray) -> np.ndarray:
        """Process block by block."""
        try:
            blocks = [
                node.m_process(signal[start : start + BLOCK].copy()).copy()
                for start in range(0, signal.shape[0], BLOCK)
            ]
            return np.concatenate(blocks)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_FixedLatency(node: AudioNode) -> int:
        """Latency beyond the lookahead time, a number of samples that no rate changes."""
        try:
            if not isinstance(node, ILatencyReportingNode):
                return 0
            lookahead_ms = node.m_get_all_parameters()["lookahead"]
            assert isinstance(lookahead_ms, float)
            lookahead = round(lookahead_ms * node.m_get_sample_rate() / 1000.0)
            return node.m_get_latency_samples() - lookahead
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", [16000, 44100, 96000])
    @pytest.mark.parametrize("kind", list(SETTINGS), ids=lambda kind: kind.__name__)
    def test_a_changed_rate_equals_a_node_built_at_it(
        self, kind: NodeKind, rate: int
    ) -> None:
        """Same output and lookahead in time; the limiter still holds its ceiling."""
        try:
            changed = self.c_Node(kind, START_RATE)
            self.c_Run(changed, self.c_Signal(START_RATE))
            fixed_latency = self.c_FixedLatency(changed)
            assert changed.m_set_sample_rate(rate).m_is_ok()
            assert changed.m_reset()
            signal = self.c_Signal(rate)
            out = self.c_Run(changed, signal)
            np.testing.assert_allclose(out, self.c_Run(self.c_Node(kind, rate), signal), atol=1e-6)
            assert self.c_FixedLatency(changed) == fixed_latency
            if kind is PeakLimiterNode:
                peaks = np.zeros(out.shape[0], dtype=np.float64)
                true_peak = TruePeakOversampler().m_detect_peaks_into(out, peaks, out.shape[0])
                assert DspUnitConverter.s_LinearToDb(true_peak) <= CEILING_DB + 0.05
        except Exception:
            raise
        finally:
            pass
