"""Moving the compressor's lookahead slider while sound plays does not click."""

import numpy as np
import pytest

from src.dsp_core import NodeIds
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.compressor import CompressorNode, CompressorParamKeys
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.hpf_click_meter import HpfClickMeter


class TestCompressorLookaheadChange:
    """The old and the new delay are blended; then the sound is delayed by the new lookahead."""

    RATIO_OFF: float = 1.0
    LAST_LOOKAHEAD_MS: float = 5.0
    LAST_DELAY: int = 240

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    @pytest.mark.parametrize("ratio", [RATIO_OFF, 4.0])
    def test_lookahead_steps_are_click_free(self, block: int, ratio: float) -> None:
        """Large steps, a slider drag with a step in every block, and the final delay."""
        try:
            settings: dict[str, object] = {
                CompressorParamKeys.RATIO: ratio,
                CompressorParamKeys.LOOKAHEAD: self.LAST_LOOKAHEAD_MS,
            }
            node = BypassProbe.s_Node(NodeIds.COMP, settings)
            assert isinstance(node, CompressorNode)
            start = BypassProbe.s_Blocks(BypassTestConstants.WARM_S, block)
            pause = BypassProbe.s_Blocks(BypassTestConstants.BYPASS_S, block)
            steps = [0.0, self.LAST_LOOKAHEAD_MS, 1.0]
            values = {start + index * pause: step for index, step in enumerate(steps)}
            drag = start + len(steps) * pause
            values.update({drag + index: float(index) for index in range(6)})
            total = (
                drag + pause + BypassProbe.s_Blocks(BypassTestConstants.RESUME_S, block)
            ) * block
            sound = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
            )

            def Move_Slider(index: int) -> bool:
                """Set the lookahead planned for this block."""
                key = CompressorParamKeys.LOOKAHEAD
                return index not in values or node.m_set_parameter(key, values[index]).m_is_ok()

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, Move_Slider)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            assert (
                BypassProbe.s_ClickDbfs(out, start * block, total)
                <= BypassTestConstants.MAX_CLICK_DBFS
            )
            if ratio == self.RATIO_OFF:
                tail = slice(total - block, total)
                delayed = sound[total - block - self.LAST_DELAY : total - self.LAST_DELAY]
                gain = float(np.dot(out[tail], delayed) / np.dot(delayed, delayed))
                assert np.allclose(out[tail], gain * delayed, atol=1e-3)
                # With ratio 1 the make-up gain is all the node does; silence would fit the above.
                makeup_db = node.m_get_all_parameters()[CompressorParamKeys.MAKEUP]
                assert isinstance(makeup_db, float)
                assert abs(DspUnitConverter.s_LinearToDb(gain) - makeup_db) < 0.1
        except Exception:
            raise
        finally:
            pass
