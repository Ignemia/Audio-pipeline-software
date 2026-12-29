"""Echo Cancellation forgets old speaker sound after a pause but keeps what it learned."""

import numpy as np
import pytest

from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from tests.test_dsp.utils import Aec_Apply_Sparse_Rir, Aec_Make_Far_End_Signal


class TestEchoCancellationResumeHistory:
    """A resume, or speaker cancelling switched off and on, starts with an empty reference."""

    RATE: int = 48000
    BLOCK: int = 128
    TRAIN_BLOCKS: int = 1125  # 3 s
    PAUSE_BLOCKS: int = 32
    FIRST_BLOCKS: int = 8  # 21 ms: old speaker sound would still be in the delay line
    CHECK_BLOCKS: int = 75  # 0.2 s: too short to learn the echo path again
    ECHO_DELAY: int = 480
    MIN_FIRST_REDUCTION_DB: float = 20.0  # with old sound: 18 dB (resume), 15 dB (switch)
    MIN_LEARNED_REDUCTION_DB: float = 30.0  # with lost weights: below 10 dB

    @staticmethod
    def c_Run(node: EchoCancellationNode, mic: np.ndarray, reference: np.ndarray) -> np.ndarray:
        """Send both signals through the node block by block and join the output."""
        try:
            block = TestEchoCancellationResumeHistory.BLOCK
            out: list[np.ndarray] = []
            for start in range(0, mic.shape[0], block):
                node.m_set_reference_buffer(reference[start : start + block], has_signal=True)
                out.append(node.m_process(mic[start : start + block].copy()).copy())
            assert node.m_get_fault_state().m_get_total_failures() == 0
            return np.concatenate(out)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ReductionDb(echo: np.ndarray, out: np.ndarray) -> float:
        """Return how many dB of the echo the node removed."""
        try:
            return float(10.0 * np.log10(np.mean(echo**2) / (np.mean(out**2) + 1e-12)))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_toggle", [False, True], ids=["resume", "aec_off_and_on"])
    def test_pause_clears_old_sound_and_keeps_the_learned_echo_path(self, is_toggle: bool) -> None:
        """New speaker sound is cancelled from the first blocks on, with the same delay."""
        try:
            node = EchoCancellationNode(sample_rate=self.RATE)
            assert node.m_set_parameter(AecParamKeys.DEREVERB_ENABLED, is_toggle).m_is_ok()
            reference = Aec_Make_Far_End_Signal(self.TRAIN_BLOCKS * self.BLOCK, seed=5)
            self.c_Run(node, Aec_Apply_Sparse_Rir(reference, self.ECHO_DELAY), reference)
            delay = node.m_get_delay_estimator().m_get_applied_delay_samples()
            assert node.m_get_delay_estimator().m_is_locked()

            if is_toggle:
                silence = np.zeros(self.PAUSE_BLOCKS * self.BLOCK, dtype=np.float32)
                assert node.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, False).m_is_ok()
                self.c_Run(node, silence, silence)
                assert node.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, True).m_is_ok()
            else:
                node.m_prepare_resume()

            fresh = Aec_Make_Far_End_Signal(self.CHECK_BLOCKS * self.BLOCK, seed=9)
            echo = Aec_Apply_Sparse_Rir(fresh, self.ECHO_DELAY)
            out = self.c_Run(node, echo, fresh)

            first = self.FIRST_BLOCKS * self.BLOCK
            first_db = self.c_ReductionDb(echo[:first], out[:first])
            assert first_db > self.MIN_FIRST_REDUCTION_DB
            learned_db = self.c_ReductionDb(echo[first:], out[first:])
            assert learned_db > self.MIN_LEARNED_REDUCTION_DB
            assert node.m_get_delay_estimator().m_is_locked()
            assert node.m_get_delay_estimator().m_get_applied_delay_samples() == delay
        except Exception:
            raise
        finally:
            pass
