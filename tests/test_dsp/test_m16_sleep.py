"""AI Denoise rests while the speech gate before it is closed (Task 16-005)."""

from typing import Any

import numpy as np
import pytest

from src.dsp_core import AudioNode
from src.dsp_graph.chain_executor import ChainExecutor
from src.dsp_math import SilenceSleepController, SleepState
from src.dsp_nodes.speech_gate import FailPolicy, SpeechGateNode
from tests.support.denoise_harness import DenoiseHarness
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_test_constants import SpeechGateTestConstants
from tests.support.stub_delay_node import StubDelayNode
from tests.support.stub_gate_node import StubGateNode

BLOCK = 480
CLOSE_AT = 48000
OPEN_AT = 96000
TOTAL = 144000


class TestDenoiseSleep:
    """Scripted gate and engine; no model."""

    @staticmethod
    def c_Node() -> tuple[Any, FakeDenoiseEngine]:
        """Return a loaded node and its engine."""
        try:
            engine = FakeDenoiseEngine()
            return DenoiseHarness.s_Make(FakeDenoiseEngineFactory(engine)), engine
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Run(
        chain: tuple[AudioNode, ...],
        gate: StubGateNode | None,
        signal: np.ndarray,
        closed: tuple[int, int] = (CLOSE_AT, OPEN_AT),
    ) -> np.ndarray:
        """Run the chain with the gate closed between two sample positions."""
        try:
            out = np.zeros_like(signal)
            for start in range(0, signal.size, BLOCK):
                if gate is not None:
                    gate.m_open = not closed[0] <= start < closed[1]
                block = signal[start : start + BLOCK].copy()
                out[start : start + BLOCK] = ChainExecutor.s_Run(block, chain)
            return out
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Expected(signal: np.ndarray, delay: int, closed: tuple[int, int]) -> np.ndarray:
        """Return the gated microphone, delay samples later."""
        try:
            gated = signal.copy()
            gated[closed[0] : closed[1]] = 0.0
            return np.concatenate((np.zeros(delay, np.float32), gated))[: signal.size]
        except Exception:
            raise
        finally:
            pass

    def test_last_word_is_complete_and_wakes_up_on_time(self) -> None:
        """T-16005-01/-03: nothing is cut off at the end, and the delay stays the same."""
        try:
            node, _ = self.c_Node()
            gate = StubGateNode()
            signal = DenoiseHarness.s_Tone(TOTAL / 48000)
            out = self.c_Run((gate, node), gate, signal)
            delay = node.m_get_latency_samples()
            expected = self.c_Expected(signal, delay, (CLOSE_AT, OPEN_AT))
            settled = 24000
            assert np.max(np.abs(out[settled:OPEN_AT] - expected[settled:OPEN_AT])) < 1e-3
            assert np.max(np.abs(out[OPEN_AT:] - expected[OPEN_AT:])) < 1e-3
        except Exception:
            raise
        finally:
            pass

    def test_asleep_is_silent_and_free(self) -> None:
        """T-16005-02: exact zeros and no model call; the panel is told."""
        try:
            node, engine = self.c_Node()
            gate = StubGateNode()
            self.c_Run((gate, node), gate, DenoiseHarness.s_Tone(2.0), (CLOSE_AT, 2 * CLOSE_AT))
            hops = engine.m_hops
            assert node.m_get_denoise_status().m_asleep is True
            hum = np.full(BLOCK, 1e-5, np.float32)
            for _ in range(20):
                assert not ChainExecutor.s_Run(hum, (gate, node)).any()
            assert engine.m_hops == hops
        except Exception:
            raise
        finally:
            pass

    def test_falling_asleep_clears_the_model_once(self) -> None:
        """What the model remembers of the last sentence is gone when the next one begins."""
        try:
            node, engine = self.c_Node()
            gate = StubGateNode()
            signal = DenoiseHarness.s_Tone(TOTAL / 48000)
            self.c_Run((gate, node), gate, signal[:CLOSE_AT], (TOTAL, TOTAL))
            resets = engine.m_resets
            self.c_Run((gate, node), gate, signal[CLOSE_AT:], (0, OPEN_AT - CLOSE_AT))
            assert node.m_get_denoise_status().m_asleep is False
            assert engine.m_resets == resets + 1
        except Exception:
            raise
        finally:
            pass

    def test_opening_while_draining_changes_nothing(self) -> None:
        """T-16005-04: a short pause sounds as if the node had never thought of resting."""
        try:
            pause = (CLOSE_AT, CLOSE_AT + 2 * BLOCK)
            signal = DenoiseHarness.s_Tone(2.0)
            node, engine = self.c_Node()
            gate = StubGateNode()
            out = self.c_Run((gate, node), gate, signal, pause)
            other, reference = self.c_Node()
            gated = signal.copy()
            gated[pause[0] : pause[1]] = 0.0
            assert np.array_equal(out, self.c_Run((other,), None, gated))
            assert engine.m_hops == reference.m_hops
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("case", ["no gate", "gate later", "gate off"])
    def test_never_sleeps_without_a_working_gate_first(self, case: str) -> None:
        """T-16005-05: AI Denoise runs all the time, as before."""
        try:
            node, engine = self.c_Node()
            gate = StubGateNode()
            chains: dict[str, tuple[AudioNode, ...]] = {
                "no gate": (node,),
                "gate later": (node, gate),
                "gate off": (gate, node),
            }
            if case == "gate off":
                gate.m_set_enabled(False)
            signal = DenoiseHarness.s_Tone(2.0)
            self.c_Run(chains[case], gate, signal, (0, signal.size))
            assert engine.m_hops == signal.size // DenoiseHarness.HOP
            status = node.m_get_denoise_status()
            assert status.m_asleep is False and status.m_speech_gate_first is False
        except Exception:
            raise
        finally:
            pass

    def test_nodes_in_between_lengthen_the_drain(self) -> None:
        """T-16005-06: speech still inside another node is waited for."""
        try:
            counts = []
            for between in (0, 4800):
                node, engine = self.c_Node()
                gate = StubGateNode()
                chain = (gate, DummyGainNode(default_gain=1.0), StubDelayNode(between), node)
                self.c_Run(chain, gate, DenoiseHarness.s_Tone(2.0), (CLOSE_AT, 2 * CLOSE_AT))
                counts.append(engine.m_hops)
            assert counts[1] - counts[0] == 4800 // BLOCK
        except Exception:
            raise
        finally:
            pass

    def test_controller_states(self) -> None:
        """Silence counts only once it has lasted for the whole drain."""
        try:
            controller = SilenceSleepController()
            seen = [controller.m_update(True, True, 100, 250) for _ in range(5)]
            assert seen == [SleepState.DRAINING] * 3 + [SleepState.ASLEEP] * 2
            assert controller.m_update(True, False, 100, 250) == SleepState.ACTIVE
            assert controller.m_update(True, True, 100, 250) == SleepState.DRAINING
            assert controller.m_update(False, True, 100, 250) == SleepState.ACTIVE
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("changes", "silent"),
        [
            ({}, True),
            ({SpeechGateTestConstants.KEY_FLOOR: -80.0}, True),
            ({SpeechGateTestConstants.KEY_FLOOR: -40.0}, False),
            ({SpeechGateTestConstants.KEY_GATE_MODE: SpeechGateTestConstants.MODE_OBSERVE}, False),
        ],
    )
    def test_speech_gate_reports_silence(self, changes: dict[str, object], silent: bool) -> None:
        """Only a closed gate that really mutes counts as silence; bypassing it wakes the node."""
        try:
            quiet = np.zeros(200, np.float32)
            gate = SpeechGateNode(
                runner=ScriptedVadRunner(quiet, SpeechGateTestConstants.HOP_SILERO)
            )
            params: dict[str, object] = {
                SpeechGateTestConstants.KEY_FAIL_POLICY: FailPolicy.FAIL_CLOSED.value,
                **changes,
            }
            applied = gate.m_apply_parameter_batch(params)
            assert applied.m_is_ok(), applied.m_get_message()
            for _ in range(200):
                gate.m_process(np.zeros(BLOCK, np.float32))
            assert gate.m_is_output_silent() == silent
            gate.m_set_enabled(False)
            gate.m_process(np.zeros(BLOCK, np.float32))
            assert not gate.m_is_output_silent()
        except Exception:
            raise
        finally:
            pass

    def test_a_solo_copy_that_plays_its_input_is_not_silent(self) -> None:
        """QUALITY-R4-51: AI Denoise stays awake until a copy that fails closed really gates."""
        try:
            quiet = np.zeros(1, np.float32)
            gate = SpeechGateNode(
                runner=ScriptedVadRunner(quiet, SpeechGateTestConstants.HOP_SILERO)
            )
            closed = FailPolicy.FAIL_CLOSED.value
            policy: dict[str, object] = {SpeechGateTestConstants.KEY_FAIL_POLICY: closed}
            assert gate.m_apply_parameter_batch(policy).m_is_ok()
            assert gate.m_configure_as_shadow() and gate.m_set_dry_start(True)
            node, _ = self.c_Node()
            signal = DenoiseHarness.s_Tone(TOTAL / 48000)
            gated, heard = np.zeros_like(signal), np.zeros_like(signal)
            for start in range(0, signal.size, BLOCK):
                part = slice(start, start + BLOCK)
                gated[part] = gate.m_process(signal[part].copy())
                silent = gate.m_is_output_silent()
                assert node.m_set_upstream_gate(True, silent, 0)
                heard[part] = node.m_process(gated[part].copy())
            assert np.count_nonzero(gated) > 10 * BLOCK  # the warm-up was heard
            assert gate.m_is_output_silent() and np.max(np.abs(gated[-BLOCK:])) < 1e-6
            delay = node.m_get_latency_samples()
            settled = 2 * delay
            expected = np.concatenate((np.zeros(delay, np.float32), gated))[: signal.size]
            assert np.max(np.abs(heard[settled:] - expected[settled:])) < 1e-3
        except Exception:
            raise
        finally:
            pass
