"""Echo Cancellation gives the same samples for every buffer size the app offers."""

import numpy as np
import pytest

from src.audio import BufferSizePreset
from src.dsp_core import NodeConfigMode
from src.dsp_nodes.aec import AecConstants, AecParamKeys, EchoCancellationNode
from tests.test_dsp.utils import Aec_Apply_Sparse_Rir, Aec_Make_Far_End_Signal


class TestEchoCancellationBlockSizes:
    """The block size only changes when the sound arrives, never the sound itself."""

    RATE: int = 48000
    HOP: int = AecConstants.PBFDAF_BLOCK_SIZE
    BLOCKS_OF_LARGEST: int = 5
    LARGEST_RESAMPLED: int = 24576  # 8192 samples of a 16 kHz microphone at 48 kHz
    VOICE_LEVEL: float = 0.05
    ECHO_DELAY: int = 480

    @staticmethod
    def c_MakeSignals(length: int) -> tuple[np.ndarray, np.ndarray]:
        """Return (microphone, speaker reference): a quiet voice stand-in over a speaker echo."""
        try:
            reference = Aec_Make_Far_End_Signal(length, seed=5)
            echo = Aec_Apply_Sparse_Rir(
                reference, delay_samples=TestEchoCancellationBlockSizes.ECHO_DELAY
            )
            voice = Aec_Make_Far_End_Signal(length, seed=6)
            mic = echo + TestEchoCancellationBlockSizes.VOICE_LEVEL * voice
            return (mic.astype(np.float32), reference)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Render(mic: np.ndarray, reference: np.ndarray, block: int) -> np.ndarray:
        """Send both signals through a fresh node in blocks of one size and join the output."""
        try:
            node = EchoCancellationNode(sample_rate=TestEchoCancellationBlockSizes.RATE)
            out: list[np.ndarray] = []
            for start in range(0, mic.shape[0] - block + 1, block):
                node.m_set_reference_buffer(reference[start : start + block], has_signal=True)
                out.append(node.m_process(mic[start : start + block].copy()).copy())
            assert node.m_get_fault_state().m_get_total_failures() == 0
            return np.concatenate(out)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("preset", list(BufferSizePreset))
    def test_every_buffer_size_gives_the_same_samples(self, preset: BufferSizePreset) -> None:
        """Each size equals the 128-sample run, later by the hop queue; no sample is lost."""
        try:
            length = BufferSizePreset.EXTREME.value * self.BLOCKS_OF_LARGEST
            mic, reference = self.c_MakeSignals(length)
            expected = self.c_Render(mic, reference, self.HOP)
            assert float(np.max(np.abs(expected))) > self.VOICE_LEVEL

            actual = self.c_Render(mic, reference, preset.value)

            queue_delay = 0 if preset.value == self.HOP else self.HOP
            assert actual.shape == expected.shape
            assert not np.any(actual[:queue_delay])
            np.testing.assert_array_equal(
                actual[queue_delay:], expected[: length - queue_delay]
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("preset", list(BufferSizePreset))
    def test_without_speaker_sound_the_voice_is_only_delayed(
        self, preset: BufferSizePreset
    ) -> None:
        """The canceller is on and nothing plays: every sample comes out once, unchanged."""
        try:
            node = EchoCancellationNode(sample_rate=self.RATE)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            assert node.m_set_parameter(AecParamKeys.RES_DEPTH_DB, 0.0).m_is_ok()
            assert node.m_is_aec_effective()
            block = preset.value
            voice = Aec_Make_Far_End_Signal(BufferSizePreset.EXTREME.value * 3, seed=6)
            silence = np.zeros(block, dtype=np.float32)
            out: list[np.ndarray] = []
            for start in range(0, voice.shape[0], block):
                node.m_set_reference_buffer(silence, has_signal=False)
                out.append(node.m_process(voice[start : start + block].copy()).copy())
            delay = node.m_get_latency_samples()
            assert delay == (0 if block == self.HOP else self.HOP)
            expected = np.concatenate((np.zeros(delay, np.float32), voice))[: voice.shape[0]]
            np.testing.assert_array_equal(np.concatenate(out), expected)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [2229, 8917, LARGEST_RESAMPLED])
    def test_resampled_blocks_lose_no_samples(self, block: int) -> None:
        """A microphone at another rate makes odd and larger blocks; they are complete too."""
        try:
            length = self.LARGEST_RESAMPLED * 2
            mic, reference = self.c_MakeSignals(length)
            expected = self.c_Render(mic, reference, self.HOP)

            actual = self.c_Render(mic, reference, block)

            np.testing.assert_array_equal(
                actual[self.HOP :], expected[: actual.shape[0] - self.HOP]
            )
        except Exception:
            raise
        finally:
            pass

    def test_first_large_block_after_a_resume_is_complete(self) -> None:
        """Switching the filter back on starts with an empty queue; its first block is whole."""
        try:
            block = BufferSizePreset.HEAVY_LOAD.value
            mic, reference = self.c_MakeSignals(block * 6)
            nodes = [EchoCancellationNode(sample_rate=self.RATE) for _ in range(2)]
            outputs: list[np.ndarray] = []
            for node, step in zip(nodes, (self.HOP, block), strict=True):
                out: list[np.ndarray] = []
                for start in range(0, mic.shape[0], step):
                    if start == block * 3:
                        node.m_prepare_resume()
                    node.m_set_reference_buffer(reference[start : start + step], True)
                    out.append(node.m_process(mic[start : start + step].copy()).copy())
                outputs.append(np.concatenate(out)[block * 3 :])

            np.testing.assert_array_equal(outputs[1][self.HOP :], outputs[0][: -self.HOP])
        except Exception:
            raise
        finally:
            pass
