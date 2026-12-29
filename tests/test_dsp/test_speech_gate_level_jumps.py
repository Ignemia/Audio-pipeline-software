"""The gain of the speech gate glides wherever it has to change (no click)."""

import numpy as np
import pytest

from src.dsp_core import NodeFaultConstants
from src.dsp_nodes.speech_gate import SpeechDecisionEngine
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.hpf_click_meter import HpfClickMeter
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness
from tests.support.speech_gate_test_constants import SpeechGateTestConstants

SHUT: dict[str, object] = {
    SpeechGateTestConstants.KEY_PRESET: SpeechGateTestConstants.PRESET_CUSTOM,
    SpeechGateTestConstants.KEY_LOOKAHEAD: 40,
    SpeechGateTestConstants.KEY_RELEASE: 40.0,
}


class TestSpeechGateLevelJumps:
    """A loud tone below 200 Hz runs through a shut gate; anything above 1 kHz is a click."""

    CHANGE_S: float = 0.5
    # A decaying value cannot follow the slope of the voice; the hard cut had -9 dBFS.
    MAX_MUTE_CLICK_DBFS: float = -40.0

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    @pytest.mark.parametrize(
        ("floor", "moves"),
        [(-80.0, (-12.0,)), (-12.0, (-80.0,)), (-20.0, (-18.0, -16.0, -14.0))],
        ids=["up", "down", "dragged"],
    )
    def test_moving_the_closed_level_of_a_shut_gate_is_click_free(
        self, floor: float, moves: tuple[float, ...], block: int
    ) -> None:
        """The level glides to the new one and arrives there exactly; the gate stays shut."""
        try:
            runner = ScriptedVadRunner(
                SpeechGateHarness.s_Flat(400, 0.02), SpeechGateTestConstants.HOP_20MS
            )
            node = SpeechGateHarness.s_Make(
                runner, {**SHUT, SpeechGateTestConstants.KEY_FLOOR: floor}
            )
            change_block = int(self.CHANGE_S * SpeechGateTestConstants.RATE) // block
            total = 3 * change_block * block
            sound = HpfClickMeter.s_LowBandSignal(
                SpeechGateTestConstants.RATE, total, 1, BypassTestConstants.PHASES
            )

            def Move_Before_Block(index: int) -> bool:
                """Move the slider a step with every block from the middle of the sound on."""
                try:
                    step = index - change_block
                    if 0 <= step < len(moves):
                        change: dict[str, object] = {
                            SpeechGateTestConstants.KEY_FLOOR: moves[step]
                        }
                        assert node.m_apply_parameter_batch(change).m_is_ok()
                    return True
                except Exception:
                    raise
                finally:
                    pass

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Move_Before_Block)
            click = HpfClickMeter.s_HfClickDbfs(
                out,
                SpeechGateTestConstants.RATE,
                BypassTestConstants.CLICK_HF_HZ,
                change_block * block,
            )
            assert click <= BypassTestConstants.MAX_CLICK_DBFS, click
            delay = node.m_get_latency_samples()
            wanted = sound[-4800 - delay : -delay] * 10.0 ** (moves[-1] / 20.0)
            np.testing.assert_allclose(out[-4800:], wanted, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize("failures", [1, 3])
    @pytest.mark.parametrize("block", [64, 512])
    @pytest.mark.parametrize(
        ("policy", "floor"),
        [
            (SpeechGateTestConstants.POLICY_OPEN, -80.0),
            (SpeechGateTestConstants.POLICY_OPEN, -20.0),
            (SpeechGateTestConstants.POLICY_CLOSED, -80.0),
        ],
    )
    def test_failed_blocks_of_a_shut_gate_are_click_free(
        self, monkeypatch: pytest.MonkeyPatch, policy: str, floor: float, block: int, failures: int
    ) -> None:
        """The gain moves toward that of the fail policy and back from where it got to."""
        try:
            runner = ScriptedVadRunner(
                SpeechGateHarness.s_Flat(400, 0.02), SpeechGateTestConstants.HOP_20MS
            )
            node = SpeechGateHarness.s_Make(
                runner,
                {
                    **SHUT,
                    SpeechGateTestConstants.KEY_FLOOR: floor,
                    SpeechGateTestConstants.KEY_FAIL_POLICY: policy,
                },
            )
            first = int(self.CHANGE_S * SpeechGateTestConstants.RATE) // block
            total = 2 * first * block
            sound = HpfClickMeter.s_LowBandSignal(
                SpeechGateTestConstants.RATE, total, 1, BypassTestConstants.PHASES
            )
            detect = SpeechDecisionEngine.m_run

            def Fail_For_A_While(
                engine: SpeechDecisionEngine, audio: np.ndarray, count: int
            ) -> object:
                """Fail in the middle of the sound, then work again."""
                try:
                    if first <= progress[0] < first + failures:
                        raise RuntimeError("node bug")
                    return detect(engine, audio, count)
                except Exception:
                    raise
                finally:
                    pass

            def Count_Block(index: int) -> bool:
                """Remember which block comes next."""
                try:
                    progress[0] = index
                    return True
                except Exception:
                    raise
                finally:
                    pass

            progress = [0]
            monkeypatch.setattr(SpeechDecisionEngine, "m_run", Fail_For_A_While)
            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Count_Block)
            assert node.m_get_fault_state().m_get_total_failures() == failures
            click = HpfClickMeter.s_HfClickDbfs(
                out, SpeechGateTestConstants.RATE, BypassTestConstants.CLICK_HF_HZ, first * block
            )
            assert click <= BypassTestConstants.MAX_CLICK_DBFS, click
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize("failures", [1, 3, 20])
    @pytest.mark.parametrize("block", [64, 512])
    def test_an_open_gate_that_fails_closed_goes_silent_without_a_step(
        self, monkeypatch: pytest.MonkeyPatch, block: int, failures: int
    ) -> None:
        """NEW-28: the last value decays, also through good blocks that follow at once."""
        try:
            runner = ScriptedVadRunner(
                SpeechGateHarness.s_Flat(1, 0.95), SpeechGateTestConstants.HOP_20MS
            )
            closed = SpeechGateTestConstants.POLICY_CLOSED
            params = {**SHUT, SpeechGateTestConstants.KEY_FAIL_POLICY: closed}
            node = SpeechGateHarness.s_Make(runner, params)
            first = int(self.CHANGE_S * SpeechGateTestConstants.RATE) // block
            sound = HpfClickMeter.s_LowBandSignal(
                SpeechGateTestConstants.RATE, 2 * first * block, 1, BypassTestConstants.PHASES
            )

            def fail(*_args: object) -> int:
                """Break the block outside the detector."""
                try:
                    raise RuntimeError("node bug")
                except Exception:
                    raise
                finally:
                    pass

            def Break_And_Repair(index: int) -> bool:
                """Fail for some blocks from the middle of the sound on."""
                try:
                    if index == first:
                        patched.setattr(SpeechDecisionEngine, "m_run", fail)
                    if index == first + failures:
                        patched.undo()
                    return True
                except Exception:
                    raise
                finally:
                    pass

            with monkeypatch.context() as patched:
                out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Break_And_Repair)
            start = first * block
            assert abs(float(out[start - 1])) > 0.1, "the gate was not open on a loud value"
            click = HpfClickMeter.s_HfClickDbfs(
                out, SpeechGateTestConstants.RATE, BypassTestConstants.CLICK_HF_HZ, start
            )
            assert click <= self.MAX_MUTE_CLICK_DBFS, click
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize("speech", [0.02, 0.95])
    @pytest.mark.parametrize("block", [64, 512])
    @pytest.mark.parametrize(
        "policy", [SpeechGateTestConstants.POLICY_OPEN, SpeechGateTestConstants.POLICY_CLOSED]
    )
    def test_a_gate_switched_off_by_failures_comes_back_click_free(
        self, monkeypatch: pytest.MonkeyPatch, policy: str, block: int, speech: float
    ) -> None:
        """A setting lets it try again: it goes on with its own delay and gain, no input."""
        try:
            runner = ScriptedVadRunner(
                SpeechGateHarness.s_Flat(400, speech), SpeechGateTestConstants.HOP_20MS
            )
            node = SpeechGateHarness.s_Make(
                runner, {**SHUT, SpeechGateTestConstants.KEY_FAIL_POLICY: policy}
            )
            first = int(self.CHANGE_S * SpeechGateTestConstants.RATE) // block
            back = first + 2 * NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT
            sound = HpfClickMeter.s_LowBandSignal(
                SpeechGateTestConstants.RATE, 3 * first * block, 1, BypassTestConstants.PHASES
            )

            def fail(*_args: object) -> int:
                """Break the block outside the detector."""
                try:
                    raise RuntimeError("node bug")
                except Exception:
                    raise
                finally:
                    pass

            def Break_And_Repair(index: int) -> bool:
                """Fail from the middle of the sound until the breaker tripped, then recover."""
                try:
                    if index == first:
                        patched.setattr(SpeechDecisionEngine, "m_run", fail)
                    if index == back:
                        assert node.m_get_fault_state().m_is_tripped()
                        patched.undo()
                        assert node.m_set_parameter(
                            SpeechGateTestConstants.KEY_HANGOVER, 100.0
                        ).m_is_ok()
                    return True
                except Exception:
                    raise
                finally:
                    pass

            with monkeypatch.context() as patched:
                out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Break_And_Repair)
            assert not node.m_get_fault_state().m_is_tripped()
            click = HpfClickMeter.s_HfClickDbfs(
                out, SpeechGateTestConstants.RATE, BypassTestConstants.CLICK_HF_HZ, back * block
            )
            assert click <= BypassTestConstants.MAX_CLICK_DBFS, click
            is_loud = float(np.max(np.abs(out[-block:]))) > 0.01
            assert is_loud == (speech > 0.5), "the gate does not decide again"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("has_run", [True, False])
    @pytest.mark.parametrize("lookahead_ms", [20, 120])
    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    def test_switching_the_gate_on_during_speech_is_click_free(
        self, block: int, lookahead_ms: int, has_run: bool
    ) -> None:
        """NEW-40: the first sound out of the emptied delay rises over the attack."""
        try:
            runner = ScriptedVadRunner(
                SpeechGateHarness.s_Flat(1, 0.95), SpeechGateTestConstants.HOP_20MS
            )
            node = SpeechGateHarness.s_Make(
                runner, {SpeechGateTestConstants.KEY_LOOKAHEAD: lookahead_ms}
            )
            part = int(self.CHANGE_S * SpeechGateTestConstants.RATE) // block
            sound = HpfClickMeter.s_LowBandSignal(
                SpeechGateTestConstants.RATE, 3 * part * block, 1, BypassTestConstants.PHASES
            )

            def Switch(index: int) -> bool:
                """Off for the second part of the sound (the first too, unless it has run); on."""
                try:
                    if index == (part if has_run else 0):
                        assert node.m_set_enabled(False)
                    if index == 2 * part:
                        assert node.m_set_enabled(True)
                    return True
                except Exception:
                    raise
                finally:
                    pass

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Switch)
            click = HpfClickMeter.s_HfClickDbfs(
                out, SpeechGateTestConstants.RATE, BypassTestConstants.CLICK_HF_HZ, 2 * part * block
            )
            assert click <= BypassTestConstants.MAX_CLICK_DBFS, click
            delay = node.m_get_latency_samples()
            np.testing.assert_array_equal(out[-4800:], sound[-4800 - delay : -delay])
        except Exception:
            raise
        finally:
            pass
