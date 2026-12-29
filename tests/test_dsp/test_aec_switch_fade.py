"""Switching speaker cancelling or dereverb inside a running node is as soft as a bypass."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.hpf_click_meter import HpfClickMeter


class TestEchoCancellationSwitchFade:
    """The last feature that goes off, and the first that comes on, blends with the dry sound."""

    CASES: tuple[tuple[dict[str, object], str, object, object], ...] = (
        ({AecParamKeys.DEREVERB_ENABLED: False}, AecParamKeys.CANCEL_SPEAKER_LOOP, False, True),
        ({AecParamKeys.DEREVERB_ENABLED: False}, AecParamKeys.AEC_STRENGTH, 0, 80),
        ({AecParamKeys.CANCEL_SPEAKER_LOOP: False}, AecParamKeys.DEREVERB_ENABLED, False, True),
        (
            {AecParamKeys.CANCEL_SPEAKER_LOOP: False, AecParamKeys.DEREVERB_ENABLED: True},
            AecParamKeys.DEREVERB_STRENGTH,
            0,
            50,
        ),
    )

    @staticmethod
    def c_AdvancedNode(params: dict[str, object]) -> EchoCancellationNode:
        """Canceller without dereverb and residual echo stage unless params ask for them."""
        try:
            node = EchoCancellationNode(sample_rate=BypassTestConstants.FS)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            basis: dict[str, object] = {
                AecParamKeys.DEREVERB_ENABLED: False,
                AecParamKeys.RES_DEPTH_DB: 0.0,
            }
            assert node.m_apply_parameter_batch({**basis, **params}).m_is_ok()
            return node
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [128, *BypassTestConstants.BLOCKS])
    @pytest.mark.parametrize(("params", "key", "off_value", "on_value"), CASES)
    def test_feature_switch_is_click_free(
        self, params: dict[str, object], key: str, off_value: object, on_value: object, block: int
    ) -> None:
        """Nothing above 1 kHz but the hum of the filters appears; off means untouched sound."""
        try:
            node = EchoCancellationNode(sample_rate=BypassTestConstants.FS)
            assert node.m_set_config_mode(NodeConfigMode.BASIC)
            assert node.m_apply_parameter_batch({**params, key: on_value}).m_is_ok()
            off = BypassProbe.s_Blocks(BypassTestConstants.WARM_S, block)
            on = off + BypassProbe.s_Blocks(BypassTestConstants.BYPASS_S, block)
            total = (on + BypassProbe.s_Blocks(BypassTestConstants.RESUME_S, block)) * block
            sound = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
            )
            silence = np.zeros(block, dtype=np.float32)
            values = {off: off_value, on: on_value}

            def Switch_Before_Block(index: int) -> bool:
                """Turn the feature off and on at the planned blocks."""
                if index in values:
                    assert node.m_set_parameter(key, values[index]).m_is_ok()
                return node.m_set_reference_buffer(silence, False)

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Switch_Before_Block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            assert (
                BypassProbe.s_ClickDbfs(out, off * block, on * block)
                <= BypassTestConstants.MAX_CLICK_DBFS
            )
            assert (
                BypassProbe.s_ClickDbfs(out, on * block, total)
                <= BypassTestConstants.MAX_CLICK_DBFS
            )
            faded = off * block + BypassTestConstants.FADE_48K + block
            assert np.array_equal(out[faded : on * block], sound[faded : on * block])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [128, *BypassTestConstants.BLOCKS])
    @pytest.mark.parametrize(
        ("key", "off_value", "on_value"),
        [(AecParamKeys.DEREVERB_ENABLED, False, True), (AecParamKeys.RES_DEPTH_DB, 0.0, 18.0)],
    )
    def test_spectral_path_switch_is_click_free(
        self, key: str, off_value: object, on_value: object, block: int
    ) -> None:
        """The canceller goes on while its spectral stage starts and stops: no jump in time."""
        try:
            node = self.c_AdvancedNode({key: off_value})
            on = BypassProbe.s_Blocks(BypassTestConstants.WARM_S, block)
            off = on + BypassProbe.s_Blocks(BypassTestConstants.BYPASS_S, block)
            total = (off + BypassProbe.s_Blocks(BypassTestConstants.RESUME_S, block)) * block
            sound = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
            )
            silence = np.zeros(block, dtype=np.float32)
            values = {on: on_value, off: off_value}

            def Switch_Before_Block(index: int) -> bool:
                """Start and stop the spectral stage at the planned blocks."""
                if index in values:
                    assert node.m_set_parameter(key, values[index]).m_is_ok()
                return node.m_set_reference_buffer(silence, False)

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Switch_Before_Block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            assert (
                BypassProbe.s_ClickDbfs(out, on * block, off * block)
                <= BypassTestConstants.MAX_CLICK_DBFS
            )
            assert (
                BypassProbe.s_ClickDbfs(out, off * block, total)
                <= BypassTestConstants.MAX_CLICK_DBFS
            )
        except Exception:
            raise
        finally:
            pass

    def test_spectral_path_does_not_replay_old_sound(self) -> None:
        """The sound from before the pause of the spectral stage is not heard after it."""
        try:
            node = self.c_AdvancedNode({AecParamKeys.RES_DEPTH_DB: 18.0})
            silence = np.zeros(BypassTestConstants.BLOCK, dtype=np.float32)
            loud = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, BypassTestConstants.BLOCK, 1, BypassTestConstants.PHASES
            )
            for _ in range(20):
                node.m_process(loud)
            assert node.m_set_parameter(AecParamKeys.RES_DEPTH_DB, 0.0).m_is_ok()
            for _ in range(20):
                node.m_process(silence)
            assert node.m_set_parameter(AecParamKeys.RES_DEPTH_DB, 18.0).m_is_ok()
            peaks = [float(np.max(np.abs(node.m_process(silence)))) for _ in range(20)]
            assert max(peaks) <= BypassTestConstants.MAX_SILENT_PEAK
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    def test_cancelling_switch_beside_dereverb_is_click_free(self, block: int) -> None:
        """The echo comes back and goes away again softly while dereverb stays on."""
        try:
            node = self.c_AdvancedNode(
                {
                    AecParamKeys.DEREVERB_ENABLED: True,
                    AecParamKeys.DELAY_MODE: "manual",
                    AecParamKeys.MANUAL_DELAY_MS: 0.0,
                }
            )
            off = BypassProbe.s_Blocks(3.0, block)  # the echo is learned by then
            on = off + BypassProbe.s_Blocks(BypassTestConstants.BYPASS_S, block)
            total = (on + BypassProbe.s_Blocks(BypassTestConstants.RESUME_S, block)) * block
            speaker = 0.5 * HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
            )
            echo = np.concatenate((np.zeros(480, dtype=np.float32), 0.8 * speaker[:-480]))

            def Switch_Before_Block(index: int) -> bool:
                """Stop and start cancelling at the planned blocks."""
                if index in (off, on):
                    assert node.m_set_parameter(
                        AecParamKeys.CANCEL_SPEAKER_LOOP, index == on
                    ).m_is_ok()
                part = slice(index * block, (index + 1) * block)
                return node.m_set_reference_buffer(speaker[part], True)

            out = HpfClickMeter.s_RunBlocks(node.m_process, echo, block, Switch_Before_Block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            middle = slice((off + on) // 2 * block, on * block)
            assert float(np.std(out[(off * block - 4800) : off * block])) < 0.01
            assert float(np.std(out[middle])) > 0.1  # the switch was audible
            assert (
                BypassProbe.s_ClickDbfs(out, off * block, on * block)
                <= BypassTestConstants.MAX_CLICK_DBFS
            )
            assert (
                BypassProbe.s_ClickDbfs(out, on * block, total)
                <= BypassTestConstants.MAX_CLICK_DBFS
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    def test_bypass_with_a_late_echo_is_click_free(self, block: int) -> None:
        """The estimate is not heard before the speaker sound of the whole echo is known."""
        try:
            echo_delay = BypassTestConstants.FS * 80 // 1000  # later than the bypass blend
            node = self.c_AdvancedNode(
                {AecParamKeys.DELAY_MODE: "manual", AecParamKeys.MANUAL_DELAY_MS: 80.0}
            )
            off = BypassProbe.s_Blocks(3.0, block)  # the echo is learned by then
            on = off + BypassProbe.s_Blocks(BypassTestConstants.BYPASS_S, block)
            total = (on + BypassProbe.s_Blocks(1.0, block)) * block
            speaker = 0.5 * HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
            )
            echo = np.zeros(total, dtype=np.float32)
            echo[echo_delay:] = 0.8 * speaker[:-echo_delay]

            def Bypass_Before_Block(index: int) -> bool:
                """Bypass the node and switch it on again at the planned blocks."""
                try:
                    if index in (off, on):
                        assert node.m_set_enabled(index == on)
                    part = slice(index * block, (index + 1) * block)
                    return node.m_set_reference_buffer(speaker[part], True)
                except Exception:
                    raise
                finally:
                    pass

            out = HpfClickMeter.s_RunBlocks(node.m_process, echo, block, Bypass_Before_Block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            assert float(np.std(out[(off * block - 4800) : off * block])) < 0.01
            assert float(np.std(out[-4800:])) < 0.01  # the path was kept
            assert (
                BypassProbe.s_ClickDbfs(out, on * block, total)
                <= BypassTestConstants.MAX_CLICK_DBFS
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    @pytest.mark.parametrize("key", [None, AecParamKeys.CANCEL_SPEAKER_LOOP])
    def test_start_in_a_room_with_reflections_is_soft_and_soon(
        self, key: str | None, block: int
    ) -> None:
        """No reflection clicks when the node (key None) or its cancelling starts again.

        And nothing waits for the last one: most of the echo is gone after 75 ms.
        """
        try:
            node = self.c_AdvancedNode(
                {
                    AecParamKeys.DEREVERB_ENABLED: key is not None,  # the node itself stays on
                    AecParamKeys.DELAY_MODE: "manual",
                    AecParamKeys.MANUAL_DELAY_MS: 0.0,
                }
            )
            off = BypassProbe.s_Blocks(3.0, block)  # the echo is learned by then
            on = off + BypassProbe.s_Blocks(BypassTestConstants.BYPASS_S, block)
            total = (on + BypassProbe.s_Blocks(1.0, block)) * block
            speaker = 0.5 * HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
            )
            echo = np.zeros(total, dtype=np.float32)
            for delay_ms, gain in ((5, 0.6), (25, 0.5), (45, 0.4)):
                delay = BypassTestConstants.FS * delay_ms // 1000
                echo[delay:] += gain * speaker[:-delay]

            def Switch_Before_Block(index: int) -> bool:
                """Stop and start the node or its cancelling at the planned blocks."""
                try:
                    if index in (off, on):
                        if key is None:
                            assert node.m_set_enabled(index == on)
                        else:
                            assert node.m_set_parameter(key, index == on).m_is_ok()
                    part = slice(index * block, (index + 1) * block)
                    return node.m_set_reference_buffer(speaker[part], True)
                except Exception:
                    raise
                finally:
                    pass

            out = HpfClickMeter.s_RunBlocks(node.m_process, echo, block, Switch_Before_Block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            assert (
                BypassProbe.s_ClickDbfs(out, on * block, total)
                <= BypassTestConstants.MAX_CLICK_DBFS
            )
            settled = on * block + round(
                BypassTestConstants.ECHO_SETTLED_FROM_S * BypassTestConstants.FS
            )
            cycle = slice(settled, settled + BypassTestConstants.FS // 40)
            assert float(np.std(out[cycle])) < 0.3 * float(np.std(echo[cycle]))
        except Exception:
            raise
        finally:
            pass
