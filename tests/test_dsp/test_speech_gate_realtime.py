"""Real-time safety of SpeechGateNode.m_process_core (AGENTS: no alloc / locks / I/O)."""

import pytest

from src.dsp_nodes.speech_gate import SpeechGateNode
from tests.support.allocation_meter import AllocationMeter
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

BASE: dict[str, object] = {
    K.KEY_PRESET: K.PRESET_CUSTOM,
    K.KEY_ONSET: 0.0,
    K.KEY_HANGOVER: 0.0,
    K.KEY_MIN_HOLD: 0.0,
    K.KEY_SMOOTH: 0.0,
    K.KEY_LOOKAHEAD: 40,
}
ALLOC_BUDGET_BYTES = 2048
LARGE_BLOCK = 8192


class TestSpeechGateRealtime:
    """Zero steady-state allocation, bounded ring behaviour."""

    @pytest.mark.parametrize("threaded", [False, True], ids=["inline", "worker"])
    def test_a_block_makes_no_new_array(
        self, monkeypatch: pytest.MonkeyPatch, threaded: bool
    ) -> None:
        """Not in the node and not in what it calls: engine, worker, fade, look-ahead.

        On its own thread the detector is stopped here, so that only the audio side is measured;
        its ring runs full in between. The detector itself is a script without arrays.
        """
        try:
            node = SpeechGateNode(
                sample_rate=K.RATE, runner=ScriptedVadRunner(H.s_Flat(20000, 0.9), K.HOP_20MS)
            )
            assert node.m_apply_parameter_batch(BASE).m_is_ok()
            if threaded:
                H.s_UseWorkerWithoutThread(monkeypatch, node)
            block = H.s_Tone(1.0)[:LARGE_BLOCK]
            for _ in range(10):
                node.m_process(block)

            def run_block() -> bool:
                """One more block of the running sound."""
                return node.m_process(block).shape == block.shape

            single = AllocationMeter.s_PeakBytes(run_block, repeats=1)
            assert single < block.nbytes // 4, single
            many = AllocationMeter.s_PeakBytes(run_block, repeats=300)
            assert many - single < ALLOC_BUDGET_BYTES, (single, many)
        except Exception:
            raise
        finally:
            pass

    def test_sample_ring_overflow_is_counted_not_blocking(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """With the worker in use but not running the ring fills, drops newest and counts."""
        try:
            node = SpeechGateNode(
                sample_rate=K.RATE, runner=ScriptedVadRunner(H.s_Flat(10, 0.9), K.HOP_20MS)
            )
            node.m_apply_parameter_batch(BASE)
            H.s_UseWorkerWithoutThread(monkeypatch, node)
            H.s_Run(node, H.s_Tone(3.0))  # more than the ring holds at 48 kHz (131072 samples)
            assert H.s_Metric(node, K.TEL_DROPPED) > 0
        except Exception:
            raise
        finally:
            pass
