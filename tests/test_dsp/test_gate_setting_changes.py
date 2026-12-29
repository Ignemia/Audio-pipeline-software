"""Noise Gate settings may be changed while sound runs, without a click and without old sound.

The echo canceller has the same checks in test_aec_switch_fade.py, the high-pass in
test_highpass_transients.py.
"""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_nodes.gate import GateConstants, GateParamKeys, GateState, NoiseGateNode
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.hpf_click_meter import HpfClickMeter

OPEN: dict[str, object] = {GateParamKeys.THRESH: -40.0, GateParamKeys.CLOSE_THRESH: -46.0}
SHUT: dict[str, object] = {GateParamKeys.THRESH: 0.0, GateParamKeys.CLOSE_THRESH: -1.0}
# (settings before, settings that change, state after). The tone is at -8 dBFS RMS.
CASES: tuple[tuple[dict[str, object], dict[str, object], GateState], ...] = (
    (OPEN, SHUT, GateState.CLOSED),
    (SHUT, OPEN, GateState.OPEN),
    (OPEN, {GateParamKeys.CLOSE_THRESH: -60.0}, GateState.OPEN),
    (OPEN, {GateParamKeys.FLOOR: -12.0}, GateState.OPEN),
    (OPEN, {GateParamKeys.DETECT_MODE: "Peak"}, GateState.OPEN),
    (
        {**OPEN, GateParamKeys.DETECT_MODE: "Peak"},
        {GateParamKeys.DETECT_MODE: "RMS"},
        GateState.OPEN,
    ),
    (OPEN, {GateParamKeys.RMS_WINDOW_MS: 50.0}, GateState.OPEN),
    (OPEN, {GateParamKeys.LOOKAHEAD_MS: 50.0}, GateState.OPEN),
    ({**OPEN, GateParamKeys.LOOKAHEAD_MS: 50.0}, {GateParamKeys.LOOKAHEAD_MS: 0.0}, GateState.OPEN),
    (
        {**OPEN, GateParamKeys.LOOKAHEAD_MS: 10.0},
        {GateParamKeys.LOOKAHEAD_MS: 20.0},
        GateState.OPEN,
    ),
    (
        {**OPEN, GateParamKeys.LOOKAHEAD_MS: 20.0},
        {GateParamKeys.LOOKAHEAD_MS: 30.0, **SHUT},
        GateState.CLOSED,
    ),
)


class TestGateSettingChanges:
    """A loud tone below 200 Hz runs; anything above 1 kHz in the output is a click."""

    @staticmethod
    def c_Node(settings: dict[str, object]) -> NoiseGateNode:
        """Gate without side-chain filter, which would not hear the low tone."""
        try:
            node = NoiseGateNode(sample_rate=BypassTestConstants.FS)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            basis: dict[str, object] = {
                GateParamKeys.ATTACK: 20.0,
                GateParamKeys.HOLD: 20.0,
                GateParamKeys.RELEASE: 30.0,
                GateParamKeys.FLOOR: -80.0,
                GateParamKeys.SIDECHAIN_ENABLED: False,
                GateParamKeys.AUTO_FLOOR_MARGIN: False,
            }
            assert node.m_apply_parameter_batch({**basis, **settings}).m_is_ok()
            return node
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    @pytest.mark.parametrize(("before", "change", "state"), CASES)
    def test_a_change_is_click_free(
        self, before: dict[str, object], change: dict[str, object], state: GateState, block: int
    ) -> None:
        """The change is heard, but only as a soft one."""
        try:
            node = self.c_Node(before)
            change_block = BypassTestConstants.FS // 2 // block
            total = 2 * change_block * block
            sound = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
            )

            def change_settings(index: int) -> bool:
                """Change the settings in the middle of the sound."""
                if index == change_block:
                    assert node.m_apply_parameter_batch(change).m_is_ok()
                return True

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, change_settings)
            start = change_block * block
            click = HpfClickMeter.s_HfClickDbfs(
                out, BypassTestConstants.FS, BypassTestConstants.CLICK_HF_HZ, start
            )
            assert click <= BypassTestConstants.MAX_CLICK_DBFS, click
            assert node.m_get_gate_state() == state
            end = slice(total - 4800, total)
            delay = node.m_get_latency_samples()
            wanted = sound[end.start - delay : end.stop - delay]
            if state == GateState.OPEN:
                np.testing.assert_allclose(out[end], wanted, atol=1e-6)
            else:
                assert float(np.max(np.abs(out[end]))) <= 2e-4
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    @pytest.mark.parametrize(("floor", "moved"), [(-80.0, -12.0), (-12.0, -80.0), (-20.0, -96.0)])
    def test_moving_the_floor_of_a_shut_gate_is_click_free(
        self, floor: float, moved: float, block: int
    ) -> None:
        """The level glides to the new floor and arrives there exactly; the gate stays shut."""
        try:
            node = self.c_Node({**SHUT, GateParamKeys.FLOOR: floor})
            change_block = BypassTestConstants.FS // 2 // block
            total = 3 * change_block * block
            sound = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
            )

            def move_floor(index: int) -> bool:
                """Move the slider in the middle of the sound."""
                if index == change_block:
                    assert node.m_set_parameter(GateParamKeys.FLOOR, moved).m_is_ok()
                return True

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, move_floor)
            click = HpfClickMeter.s_HfClickDbfs(
                out, BypassTestConstants.FS, BypassTestConstants.CLICK_HF_HZ, change_block * block
            )
            assert click <= BypassTestConstants.MAX_CLICK_DBFS, click
            assert node.m_get_gate_state() == GateState.CLOSED
            gain = 0.0 if moved <= GateConstants.MUTE_SNAP_DB else 10.0 ** (moved / 20.0)
            np.testing.assert_allclose(out[-4800:], sound[-4800:] * gain, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("floor", [-12.0, -80.0])
    def test_a_floor_set_before_the_first_block_applies_at_once(self, floor: float) -> None:
        """Saved settings do not fade in at the start, nor after a reset."""
        try:
            node = self.c_Node(SHUT)
            sound = np.full(BypassTestConstants.BLOCK, 0.25, np.float32)
            node.m_process(sound)
            assert node.m_reset()
            for fresh in (node, self.c_Node(SHUT)):
                assert fresh.m_set_parameter(GateParamKeys.FLOOR, floor).m_is_ok()
                wanted = sound * 10.0 ** (floor / 20.0)
                np.testing.assert_allclose(fresh.m_process(sound), wanted, rtol=1e-5)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("before", "change", "state"), CASES)
    def test_a_change_in_a_pause_replays_nothing(
        self, before: dict[str, object], change: dict[str, object], state: GateState
    ) -> None:
        """The word before the pause has gone through; no setting brings it back."""
        try:
            node = self.c_Node(before)
            block = BypassTestConstants.BLOCK
            word = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, 48 * block, 1, BypassTestConstants.PHASES
            )
            for start in range(0, word.shape[0], block):
                node.m_process(word[start : start + block])
            silence = np.zeros(block, dtype=np.float32)
            for _ in range(20):
                node.m_process(silence)
            assert node.m_apply_parameter_batch(change).m_is_ok()
            peaks = [float(np.max(np.abs(node.m_process(silence)))) for _ in range(20)]
            assert max(peaks) <= BypassTestConstants.MAX_SILENT_PEAK, state
        except Exception:
            raise
        finally:
            pass
