"""Switching the DC blocker of the mic input while sound runs does not click."""

import numpy as np
import pytest

from src.dsp_core import NodeIds
from src.dsp_nodes.io_common import IoNodeParamKeys
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.hpf_click_meter import HpfClickMeter


class TestMicInputDcSwitch:
    """The raw and the filtered sound are blended, and the filter starts with empty memory."""

    OFFSET: float = 0.1

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    def test_switching_is_click_free(self, block: int) -> None:
        """Off and on again under a loud low tone with a DC offset stays below the limit."""
        try:
            node = BypassProbe.s_Node(NodeIds.INPUT, {IoNodeParamKeys.DC_BLOCK: True})
            off = BypassProbe.s_Blocks(BypassTestConstants.WARM_S, block)
            on = off + BypassProbe.s_Blocks(BypassTestConstants.BYPASS_S, block)
            total = (on + BypassProbe.s_Blocks(BypassTestConstants.RESUME_S, block)) * block
            sound = (
                HpfClickMeter.s_LowBandSignal(
                    BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
                )
                + self.OFFSET
            )
            sound = sound.astype(np.float32)
            switches = {off: False, on: True}

            def Switch_Dc_Block(index: int) -> bool:
                """Apply the switch planned for this block."""
                key = IoNodeParamKeys.DC_BLOCK
                return index not in switches or node.m_set_parameter(key, switches[index]).m_is_ok()

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Switch_Dc_Block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            raw = slice(on * block - block, on * block)
            np.testing.assert_array_equal(out[raw], sound[raw])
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

    def test_switching_on_does_not_replay_the_old_memory(self) -> None:
        """An offset from before the switch is not heard again in silence."""
        try:
            node = BypassProbe.s_Node(NodeIds.INPUT, {IoNodeParamKeys.DC_BLOCK: True})
            offset = np.full(BypassTestConstants.BLOCK, self.OFFSET, dtype=np.float32)
            silence = np.zeros(BypassTestConstants.BLOCK, dtype=np.float32)
            blocks = BypassProbe.s_Blocks(BypassTestConstants.BYPASS_S, BypassTestConstants.BLOCK)
            for _ in range(blocks):
                node.m_process(offset)
            assert node.m_set_parameter(IoNodeParamKeys.DC_BLOCK, False).m_is_ok()
            for _ in range(blocks):
                node.m_process(silence)
            assert node.m_set_parameter(IoNodeParamKeys.DC_BLOCK, True).m_is_ok()
            for _ in range(blocks):
                np.testing.assert_array_equal(node.m_process(silence), silence)
        except Exception:
            raise
        finally:
            pass
