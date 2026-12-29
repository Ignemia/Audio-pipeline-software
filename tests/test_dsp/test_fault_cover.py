"""KD-077: a block in which a node fails is covered by its delayed input, without a click."""

import numpy as np
import pytest

from src.dsp_core import (
    AudioNode,
    ILatencyReportingNode,
    IReferenceAwareNode,
    NodeFaultConstants,
    NodeIds,
)
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.hpf_click_meter import HpfClickMeter

RATE = BypassTestConstants.FS
BLOCK = 1024
BLOCKS = 60
FAILED = frozenset({30, 45, 46})  # one block alone, and two in a row
# The largest step between two samples, above that of the same run without a failure. A failure
# made steps of 0.13 to 1.47 before.
MAX_EXTRA_STEP = 0.02
LATE_CASES: tuple[tuple[str, dict[str, object]], ...] = (
    (NodeIds.GATE, {"lookaheadMs": 20.0}),
    (NodeIds.COMP, {"lookahead": 5.0}),
    (NodeIds.LIMITER, {}),
    (NodeIds.AEC, {}),
    (NodeIds.DENOISE, {}),
)
# The speech gate has its own cover: its fault output comes from its lookahead line.
COVERED_CASES = [case for case in BypassTestConstants.NODE_CASES if case[0] != NodeIds.SPEECH_GATE]


class TestFaultCover:
    """Forced failures in every node that blends its bypass."""

    @staticmethod
    def c_Fail(audio_buffer: np.ndarray) -> np.ndarray:
        """Stand for a broken DSP step."""
        try:
            raise RuntimeError(f"broken step at {audio_buffer.shape[0]} samples")
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Run(cls, node: AudioNode, sound: np.ndarray, failed: frozenset[int]) -> np.ndarray:
        """Return the output for sound while the node fails in the given blocks."""
        try:
            working = node.m_process_core
            parts: list[np.ndarray] = []
            for index in range(sound.shape[0] // BLOCK):
                node.m_process_core = cls.c_Fail if index in failed else working
                block = sound[index * BLOCK : (index + 1) * BLOCK].copy()
                if isinstance(node, IReferenceAwareNode):
                    node.m_set_reference_buffer(np.zeros(BLOCK, dtype=np.float32), False)
                parts.append(np.array(node.m_process(block)))
            return np.concatenate(parts)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize(("node_id", "params"), COVERED_CASES)
    def test_a_failure_makes_no_step(self, node_id: str, params: dict[str, object]) -> None:
        """Neither at its start, nor where the node comes back."""
        try:
            for phase in range(2):
                sound = HpfClickMeter.s_LowBandSignal(RATE, BLOCKS * BLOCK, phase, 2)
                steps: list[float] = []
                for failed in (frozenset[int](), FAILED):
                    node = BypassProbe.s_Node(node_id, params)
                    out = self.c_Run(node, sound, failed)[(min(FAILED) - 1) * BLOCK :]
                    steps.append(float(np.max(np.abs(np.diff(out)))))
                    assert node.m_get_fault_state().m_get_total_failures() == len(failed)
                assert steps[1] - steps[0] < MAX_EXTRA_STEP, (phase, steps)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize(("node_id", "params"), LATE_CASES)
    def test_a_node_that_stays_broken_keeps_its_delay(
        self, node_id: str, params: dict[str, object]
    ) -> None:
        """The input goes on as late as the node was, also after the breaker opened."""
        try:
            node = BypassProbe.s_Node(node_id, params)
            assert isinstance(node, ILatencyReportingNode)
            rng = np.random.default_rng(3)
            sound = rng.uniform(-0.3, 0.3, BLOCKS * BLOCK).astype(np.float32)
            out = self.c_Run(node, sound, frozenset(range(20, BLOCKS)))
            assert node.m_get_fault_state().m_is_tripped()
            delay = node.m_get_latency_samples()
            assert delay > 0
            start = (20 + NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT) * BLOCK
            np.testing.assert_array_equal(
                out[start:], sound[start - delay : sound.shape[0] - delay]
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_switching_off_a_broken_node_makes_no_step(self) -> None:
        """The delay ends there: the sound jumps in time, and the step decays."""
        try:
            node = BypassProbe.s_Node(NodeIds.LIMITER, {"lookahead": 5.0})
            sound = HpfClickMeter.s_LowBandSignal(RATE, BLOCKS * BLOCK, 1, 4)
            half = BLOCKS // 2 * BLOCK
            before = self.c_Run(node, sound[:half], frozenset(range(10, BLOCKS)))
            assert node.m_set_enabled(False)
            after = self.c_Run(node, sound[half:], frozenset())
            joined = np.concatenate((before[-BLOCK:], after))
            normal = float(np.max(np.abs(np.diff(sound))))
            assert float(np.max(np.abs(np.diff(joined)))) < normal + MAX_EXTRA_STEP
            np.testing.assert_array_equal(after[BLOCK:], sound[half + BLOCK :])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_the_output_cap_holds_while_a_failure_is_covered(self) -> None:
        """The decaying step may not lift the sound above what the output allows."""
        try:
            node = BypassProbe.s_Node(NodeIds.OUTPUT, {"gain": 0.0, "outputCap": -12.0})
            rng = np.random.default_rng(4)
            sound = rng.uniform(-1.0, 1.0, BLOCKS * BLOCK).astype(np.float32)
            out = self.c_Run(node, sound, frozenset({30, 32, 35}))
            assert float(np.max(np.abs(out[10 * BLOCK :]))) <= 10.0 ** (-12.0 / 20.0) + 1e-6
        except Exception:
            raise
        finally:
            pass
