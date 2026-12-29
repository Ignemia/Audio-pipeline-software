"""Switching speaker cancelling or dereverb inside a running node is as soft as a bypass."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_nodes.aec import AecParamKeys as K
from src.dsp_nodes.aec import EchoCancellationNode
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants as B
from tests.support.hpf_click_meter import HpfClickMeter


class TestEchoCancellationSwitchFade:
    """The last feature that goes off, and the first that comes on, blends with the dry sound."""

    CASES: tuple[tuple[dict[str, object], str, object, object], ...] = (
        ({K.DEREVERB_ENABLED: False}, K.CANCEL_SPEAKER_LOOP, False, True),
        ({K.DEREVERB_ENABLED: False}, K.AEC_STRENGTH, 0, 80),
        ({K.CANCEL_SPEAKER_LOOP: False}, K.DEREVERB_ENABLED, False, True),
        ({K.CANCEL_SPEAKER_LOOP: False, K.DEREVERB_ENABLED: True}, K.DEREVERB_STRENGTH, 0, 50),
    )

    @staticmethod
    def c_AdvancedNode(params: dict[str, object]) -> EchoCancellationNode:
        """Canceller without dereverb and residual echo stage unless params ask for them."""
        try:
            node = EchoCancellationNode(sample_rate=B.FS)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            basis: dict[str, object] = {K.DEREVERB_ENABLED: False, K.RES_DEPTH_DB: 0.0}
            assert node.m_apply_parameter_batch({**basis, **params}).m_is_ok()
            return node
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [128, *B.BLOCKS])
    @pytest.mark.parametrize(("params", "key", "off_value", "on_value"), CASES)
    def test_feature_switch_is_click_free(
        self, params: dict[str, object], key: str, off_value: object, on_value: object, block: int
    ) -> None:
        """Nothing above 1 kHz but the hum of the filters appears; off means untouched sound."""
        try:
            node = EchoCancellationNode(sample_rate=B.FS)
            assert node.m_set_config_mode(NodeConfigMode.BASIC)
            assert node.m_apply_parameter_batch({**params, key: on_value}).m_is_ok()
            off = BypassProbe.s_Blocks(B.WARM_S, block)
            on = off + BypassProbe.s_Blocks(B.BYPASS_S, block)
            total = (on + BypassProbe.s_Blocks(B.RESUME_S, block)) * block
            sound = HpfClickMeter.s_LowBandSignal(B.FS, total, 1, B.PHASES)
            silence = np.zeros(block, dtype=np.float32)
            values = {off: off_value, on: on_value}

            def Switch_Before_Block(index: int) -> bool:
                """Turn the feature off and on at the planned blocks."""
                if index in values:
                    assert node.m_set_parameter(key, values[index]).m_is_ok()
                return node.m_set_reference_buffer(silence, False)

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Switch_Before_Block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            assert BypassProbe.s_ClickDbfs(out, off * block, on * block) <= B.MAX_CLICK_DBFS
            assert BypassProbe.s_ClickDbfs(out, on * block, total) <= B.MAX_CLICK_DBFS
            faded = off * block + B.FADE_48K + block
            assert np.array_equal(out[faded : on * block], sound[faded : on * block])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [128, *B.BLOCKS])
    @pytest.mark.parametrize(
        ("key", "off_value", "on_value"),
        [(K.DEREVERB_ENABLED, False, True), (K.RES_DEPTH_DB, 0.0, 18.0)],
    )
    def test_spectral_path_switch_is_click_free(
        self, key: str, off_value: object, on_value: object, block: int
    ) -> None:
        """The canceller goes on while its spectral stage starts and stops: no jump in time."""
        try:
            node = self.c_AdvancedNode({key: off_value})
            on = BypassProbe.s_Blocks(B.WARM_S, block)
            off = on + BypassProbe.s_Blocks(B.BYPASS_S, block)
            total = (off + BypassProbe.s_Blocks(B.RESUME_S, block)) * block
            sound = HpfClickMeter.s_LowBandSignal(B.FS, total, 1, B.PHASES)
            silence = np.zeros(block, dtype=np.float32)
            values = {on: on_value, off: off_value}

            def Switch_Before_Block(index: int) -> bool:
                """Start and stop the spectral stage at the planned blocks."""
                if index in values:
                    assert node.m_set_parameter(key, values[index]).m_is_ok()
                return node.m_set_reference_buffer(silence, False)

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Switch_Before_Block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            assert BypassProbe.s_ClickDbfs(out, on * block, off * block) <= B.MAX_CLICK_DBFS
            assert BypassProbe.s_ClickDbfs(out, off * block, total) <= B.MAX_CLICK_DBFS
        except Exception:
            raise
        finally:
            pass

    def test_spectral_path_does_not_replay_old_sound(self) -> None:
        """The sound from before the pause of the spectral stage is not heard after it."""
        try:
            node = self.c_AdvancedNode({K.RES_DEPTH_DB: 18.0})
            silence = np.zeros(B.BLOCK, dtype=np.float32)
            loud = HpfClickMeter.s_LowBandSignal(B.FS, B.BLOCK, 1, B.PHASES)
            for _ in range(20):
                node.m_process(loud)
            assert node.m_set_parameter(K.RES_DEPTH_DB, 0.0).m_is_ok()
            for _ in range(20):
                node.m_process(silence)
            assert node.m_set_parameter(K.RES_DEPTH_DB, 18.0).m_is_ok()
            peaks = [float(np.max(np.abs(node.m_process(silence)))) for _ in range(20)]
            assert max(peaks) <= B.MAX_SILENT_PEAK
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", B.BLOCKS)
    def test_cancelling_switch_beside_dereverb_is_click_free(self, block: int) -> None:
        """The echo comes back and goes away again softly while dereverb stays on."""
        try:
            node = self.c_AdvancedNode(
                {K.DEREVERB_ENABLED: True, K.DELAY_MODE: "manual", K.MANUAL_DELAY_MS: 0.0}
            )
            off = BypassProbe.s_Blocks(3.0, block)  # the echo is learned by then
            on = off + BypassProbe.s_Blocks(B.BYPASS_S, block)
            total = (on + BypassProbe.s_Blocks(B.RESUME_S, block)) * block
            speaker = 0.5 * HpfClickMeter.s_LowBandSignal(B.FS, total, 1, B.PHASES)
            echo = np.concatenate((np.zeros(480, dtype=np.float32), 0.8 * speaker[:-480]))

            def Switch_Before_Block(index: int) -> bool:
                """Stop and start cancelling at the planned blocks."""
                if index in (off, on):
                    assert node.m_set_parameter(K.CANCEL_SPEAKER_LOOP, index == on).m_is_ok()
                part = slice(index * block, (index + 1) * block)
                return node.m_set_reference_buffer(speaker[part], True)

            out = HpfClickMeter.s_RunBlocks(node.m_process, echo, block, Switch_Before_Block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            middle = slice((off + on) // 2 * block, on * block)
            assert float(np.std(out[(off * block - 4800) : off * block])) < 0.01
            assert float(np.std(out[middle])) > 0.1  # the switch was audible
            assert BypassProbe.s_ClickDbfs(out, off * block, on * block) <= B.MAX_CLICK_DBFS
            assert BypassProbe.s_ClickDbfs(out, on * block, total) <= B.MAX_CLICK_DBFS
        except Exception:
            raise
        finally:
            pass
