"""A delay set by hand is used for the cancelling itself, over its whole range and while running."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_nodes.aec import AecParamKeys, AecTelemetryKeys, EchoCancellationNode
from tests.test_dsp.utils import Aec_Apply_Sparse_Rir, Dsp_Set_Node_Params


class TestAecManualDelay:
    """The shortest filter tail reaches 32 ms, so an echo is only removed at the right delay."""

    RATE: int = 48000
    TAIL_MS: float = 32.0
    WRONG_BY_MS: float = 60.0
    # The echo arrives a little after the set delay, like behind a speaker latency read off a tool.
    MARGIN_MS: float = 4.0
    LEARN_S: int = 2
    MIN_REMOVED_DB: float = 15.0

    @staticmethod
    def c_Node(mode: str, delay_ms: float) -> EchoCancellationNode:
        """Advanced canceller with the linear stage only: what is missing was cancelled."""
        try:
            node = EchoCancellationNode(sample_rate=TestAecManualDelay.RATE)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            Dsp_Set_Node_Params(
                node,
                {
                    AecParamKeys.DELAY_MODE: mode,
                    AecParamKeys.MANUAL_DELAY_MS: delay_ms,
                    AecParamKeys.TAIL_MS: TestAecManualDelay.TAIL_MS,
                    AecParamKeys.DEREVERB_ENABLED: False,
                    AecParamKeys.RES_DEPTH_DB: 0.0,
                },
            )
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_RemovedDb(node: EchoCancellationNode, echo_ms: float, seed: int) -> float:
        """Play noise whose echo comes echo_ms later; return the echo removed in the last 0.5 s."""
        try:
            rate = TestAecManualDelay.RATE
            count = rate * TestAecManualDelay.LEARN_S
            speaker = np.random.default_rng(seed).normal(0.0, 0.15, count).astype(np.float32)
            echo = Aec_Apply_Sparse_Rir(speaker, delay_samples=round(echo_ms * rate / 1000.0))
            out: list[np.ndarray] = []
            for start in range(0, count, 128):
                node.m_set_reference_buffer(speaker[start : start + 128], has_signal=True)
                out.append(node.m_process(echo[start : start + 128]).copy())
            late = slice(-rate // 2, None)
            left = float(np.mean(np.square(np.concatenate(out)[late])))
            return float(10.0 * np.log10(np.mean(np.square(echo[late])) / max(left, 1e-20)))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("delay_ms", [0.0, 45.0, 250.0])
    def test_the_right_delay_cancels_and_a_wrong_one_does_not(self, delay_ms: float) -> None:
        """Also at both ends of the range; the wrong delay leaves the echo as it is."""
        try:
            node = self.c_Node("manual", delay_ms)
            removed = self.c_RemovedDb(node, delay_ms + self.MARGIN_MS, seed=1)
            assert removed >= self.MIN_REMOVED_DB, removed
            shown = node.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert isinstance(shown, dict)
            assert shown[AecTelemetryKeys.ESTIMATED_DELAY_MS] == pytest.approx(delay_ms, abs=0.1)

            wrong_ms = abs(delay_ms - self.WRONG_BY_MS)
            wrong = self.c_Node("manual", wrong_ms)
            assert self.c_RemovedDb(wrong, delay_ms + self.MARGIN_MS, seed=1) < 3.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("new_ms", [0.0, 120.0, 250.0])
    @pytest.mark.parametrize("mode", ["manual", "auto"])
    def test_a_new_delay_while_running_cancels_again(self, mode: str, new_ms: float) -> None:
        """The speakers were swapped: the user sets the new delay, from manual or from auto."""
        try:
            node = self.c_Node(mode, 45.0)
            first = self.c_RemovedDb(node, 45.0 + self.MARGIN_MS, seed=1)
            assert first >= self.MIN_REMOVED_DB, first
            assert node.m_set_parameter(AecParamKeys.MANUAL_DELAY_MS, new_ms).m_is_ok()
            assert node.m_set_parameter(AecParamKeys.DELAY_MODE, "manual").m_is_ok()
            again = self.c_RemovedDb(node, new_ms + self.MARGIN_MS, seed=2)
            assert again >= self.MIN_REMOVED_DB, again
            applied = node.m_get_delay_estimator().m_get_applied_delay_samples()
            assert applied == round(new_ms * self.RATE / 1000.0)
        except Exception:
            raise
        finally:
            pass
