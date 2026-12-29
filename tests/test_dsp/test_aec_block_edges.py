"""The echo canceller adds no steps at the edges of its hops (KD-069)."""

import numpy as np
import pytest

from src.dsp_nodes.aec import AecConstants, DoubleTalkDetector, PbfdafEchoCanceller
from tests.support.sample_audio import SampleAudio


class TestAecBlockEdges:
    """A headset has no echo, so the filter never settles and changes in every hop."""

    RATE: int = 48000
    TAIL_MS: float = 64.0
    STEP_SIZE: float = 0.35
    SECONDS: float = 4.0
    VOICE_START_S: float = 1.0
    MAX_EDGE_RATIO: float = 1.5  # one hard change per hop: above 5

    @staticmethod
    def c_Subtracted(voice: np.ndarray, speaker: np.ndarray, guard: bool) -> np.ndarray:
        """Return the echo that the canceller takes out of the voice."""
        try:
            hop = AecConstants.PBFDAF_BLOCK_SIZE
            canceller = PbfdafEchoCanceller(TestAecBlockEdges.RATE, TestAecBlockEdges.TAIL_MS)
            detector = DoubleTalkDetector()
            left_over = np.zeros(hop, dtype=np.float32)
            echo = np.zeros(voice.shape[0] // hop * hop, dtype=np.float32)
            for start in range(0, echo.shape[0], hop):
                part = slice(start, start + hop)
                canceller.m_process_hop(
                    mic_hop=voice[part],
                    ref_hop=speaker[part],
                    step_size=TestAecBlockEdges.STEP_SIZE,
                    divergence_guard=guard,
                    err_out=left_over,
                    echo_out=echo[part],
                    dtd=detector,
                    has_ref=True,
                )
                np.testing.assert_allclose(left_over, voice[part] - echo[part], atol=1e-6)
            return echo
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("guard", [True, False], ids=["guarded", "unguarded"])
    def test_hop_edges_are_as_smooth_as_the_rest(self, guard: bool) -> None:
        """The curve of the subtracted sound bends no more at an edge than anywhere else."""
        try:
            hop = AecConstants.PBFDAF_BLOCK_SIZE
            start = int(self.VOICE_START_S * self.RATE)
            voice = SampleAudio.s_Named("speaker_1_noisy", self.SECONDS)[start:]
            speaker = SampleAudio.s_Named("speaker_3_clean", self.SECONDS)[start:]
            echo = self.c_Subtracted(voice, speaker, guard)
            assert float(np.max(np.abs(echo))) > 1e-3, "nothing was subtracted"
            bend = np.abs(np.diff(echo.astype(np.float64), 2))
            at_edges = np.concatenate([bend[hop - 2 :: hop], bend[hop - 1 :: hop]])
            ratio = float(np.mean(at_edges) / np.mean(bend))
            assert ratio < self.MAX_EDGE_RATIO, ratio
        except Exception:
            raise
        finally:
            pass
