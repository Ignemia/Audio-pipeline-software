"""Microphone trim, its phase switch and the output gain may change while sound runs (NEW-65)."""

import numpy as np
import pytest

from src.dsp_core import NodeIds
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.io_common import IoNodeParamKeys
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.hpf_click_meter import HpfClickMeter

Settings = dict[str, object]
SMOOTH = IoNodeParamKeys.GAIN_SMOOTH_MS
TRIM, GAIN = IoNodeParamKeys.TRIM, IoNodeParamKeys.GAIN
# (node, settings before, settings that change). The web page sends every setting each time.
CASES: tuple[tuple[str, Settings, Settings], ...] = (
    (NodeIds.INPUT, {TRIM: -24.0}, {TRIM: 12.0, SMOOTH: 5.0}),
    (NodeIds.INPUT, {TRIM: 12.0}, {TRIM: -24.0, SMOOTH: 5.0}),
    (NodeIds.INPUT, {TRIM: 0.0}, {IoNodeParamKeys.PHASE_INVERT: True, SMOOTH: 5.0}),
    (NodeIds.OUTPUT, {GAIN: -24.0}, {GAIN: 0.0, SMOOTH: 5.0}),
    (NodeIds.OUTPUT, {GAIN: 0.0}, {GAIN: -24.0, SMOOTH: 5.0}),
)


class TestIoGainChanges:
    """A tone below 200 Hz runs; anything above 1 kHz in the output is a click."""

    RUN_S: float = 0.5
    LEVEL_TOLERANCE_DB: float = 0.2  # the DC blocker turns the 40 Hz tone a little

    @classmethod
    def c_Render(
        cls, node_id: str, before: Settings, change: Settings, block: int
    ) -> tuple[np.ndarray, np.ndarray, int]:
        """Return the tone, the output and the sample at which the change came."""
        try:
            node = BypassProbe.s_Node(node_id, before)
            change_block = BypassProbe.s_Blocks(cls.RUN_S, block)
            sound = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, 2 * change_block * block, 1, BypassTestConstants.PHASES
            )

            def on_block(index: int) -> bool:
                """Change the settings, and send them again one block later."""
                try:
                    if index in (change_block, change_block + 1):
                        assert node.m_apply_parameter_batch(change).m_is_ok()
                    return True
                except Exception:
                    raise
                finally:
                    pass

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, on_block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            return sound, out, change_block * block
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    @pytest.mark.parametrize(("node_id", "before", "change"), CASES)
    def test_a_change_is_click_free_and_arrives(
        self, node_id: str, before: Settings, change: Settings, block: int
    ) -> None:
        """No click at the change, and the new gain and polarity in the end."""
        try:
            sound, out, start = self.c_Render(node_id, before, change, block)
            click = BypassProbe.s_ClickDbfs(out, start, out.shape[0])
            assert click <= BypassTestConstants.MAX_CLICK_DBFS, click
            end = slice(-start // 2, None)
            gain = float(np.dot(out[end], sound[end]) / np.dot(sound[end], sound[end]))
            assert (gain < 0.0) == (IoNodeParamKeys.PHASE_INVERT in change)
            wanted_db = {**before, **change}[TRIM if node_id == NodeIds.INPUT else GAIN]
            assert isinstance(wanted_db, float)
            gain_db = DspUnitConverter.s_LinearToDb(abs(gain))
            assert gain_db == pytest.approx(wanted_db, abs=self.LEVEL_TOLERANCE_DB)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("node_id", "gain_key"), [(NodeIds.INPUT, TRIM), (NodeIds.OUTPUT, GAIN)]
    )
    def test_without_a_smoothing_time_the_gain_jumps(self, node_id: str, gain_key: str) -> None:
        """0 ms is the choice of the user: the first sample after the change has the new gain."""
        try:
            before: Settings = {gain_key: 0.0, SMOOTH: 0.0, IoNodeParamKeys.DC_BLOCK: False}
            if node_id == NodeIds.OUTPUT:
                del before[IoNodeParamKeys.DC_BLOCK]
            change: Settings = {gain_key: -20.0}
            sound, out, start = self.c_Render(node_id, before, change, BypassTestConstants.BLOCK)
            np.testing.assert_allclose(out[:start], sound[:start], atol=1e-6)
            np.testing.assert_allclose(out[start:], 0.1 * sound[start:], atol=1e-6)
        except Exception:
            raise
        finally:
            pass
