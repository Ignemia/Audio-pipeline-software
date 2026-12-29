"""A node that runs again after its fault breaker was open starts like after a bypass."""

import numpy as np
import pytest

from src.dsp_core import AudioNode, NodeFaultConstants
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.limiter import PeakLimiterNode

BLOCK = 256
SILENT_PEAK = 1e-4


class TestNodeRearmAfterFault:
    """The sound from before the fault stays unheard."""

    @staticmethod
    def c_Trip(node: AudioNode, monkeypatch: pytest.MonkeyPatch) -> bool:
        """Open the breaker of node with a process step that fails in every block."""
        try:

            def fail(_audio_buffer: np.ndarray) -> np.ndarray:
                """Fail like a broken DSP step."""
                try:
                    raise RuntimeError("broken step")
                except Exception:
                    raise
                finally:
                    pass

            with monkeypatch.context() as broken:
                broken.setattr(node, "m_process_core", fail)
                for _ in range(NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT):
                    node.m_process(np.zeros(BLOCK, dtype=np.float32))
            return node.m_get_fault_state().m_is_tripped()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize("node_class", [PeakLimiterNode, CompressorNode])
    def test_old_sound_is_not_replayed(
        self, node_class: type[AudioNode], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The look-ahead of these nodes still held loud sound when they stopped."""
        try:
            node = node_class(node_id="node", name="Node")
            tone = 0.5 * np.sin(np.arange(BLOCK, dtype=np.float32) * 0.2, dtype=np.float32)
            for _ in range(8):
                node.m_process(tone.copy())
            assert self.c_Trip(node, monkeypatch)
            node.m_set_parameter("anyChange", 1)
            silence = np.zeros(BLOCK, dtype=np.float32)
            peaks = [float(np.max(np.abs(node.m_process(silence.copy())))) for _ in range(8)]
            assert not node.m_get_fault_state().m_is_tripped()
            assert max(peaks) < SILENT_PEAK
        except Exception:
            raise
        finally:
            pass
