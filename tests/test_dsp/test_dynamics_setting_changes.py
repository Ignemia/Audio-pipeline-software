"""The compressor and the limiter may be changed while sound runs, without a click.

The noise gate has the same checks in test_gate_setting_changes.py. The lookahead of the
compressor is moved in test_compressor_lookahead_change.py, that of the limiter in test_limiter.py.
"""

import numpy as np
import pytest

from src.dsp_core import AudioNode, NodeConfigMode, NodeIds
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.compressor import CompressorConstants, CompressorParamKeys
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys, LimiterReactionMode
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.hpf_click_meter import HpfClickMeter
from tests.support.true_peak_probe import TruePeakProbe

BASIC, ADVANCED = NodeConfigMode.BASIC, NodeConfigMode.ADVANCED
LOUD: float = 1.0
QUIET: float = 0.02  # about -42 dBFS RMS, where whispers are lifted
COMP: dict[str, object] = {CompressorParamKeys.THRESH: -20.0, CompressorParamKeys.RATIO: 4.0}
WHISPER: dict[str, object] = {CompressorParamKeys.WHISPER_BOOST: 12.0}
NO_WHISPER: dict[str, object] = {CompressorParamKeys.WHISPER_BOOST: 0.0}
LOWEST: dict[str, object] = {
    CompressorParamKeys.TARGET_VOL: CompressorConstants.MIN_TARGET_VOL_DB
}
MIDDLE: dict[str, object] = {CompressorParamKeys.TARGET_VOL: 0.0}
Setup = tuple[NodeConfigMode, dict[str, object]]
SMOOTH = LimiterReactionMode.SMOOTH.value
# Changes of the limiter's timing: the delay is rebuilt in a short silence.
TIMING_CHANGES: tuple[Setup, ...] = (
    (BASIC, {LimiterParamKeys.REACTION_MODE: SMOOTH}),
    (ADVANCED, {LimiterParamKeys.LOOKAHEAD: 5.0}),
    (ADVANCED, {LimiterParamKeys.HOLD_MS: 4.0}),
    (ADVANCED, {LimiterParamKeys.TRUE_PEAK: False}),
)
# (node, mode and settings before, mode and settings that change, level of the tone).
CASES: tuple[tuple[str, Setup, Setup, float], ...] = (
    (
        NodeIds.LIMITER,
        (ADVANCED, {LimiterParamKeys.CEILING: -3.0}),
        (ADVANCED, {LimiterParamKeys.CEILING: -12.0}),
        LOUD,
    ),
    (
        NodeIds.LIMITER,
        (ADVANCED, {LimiterParamKeys.CEILING: -12.0}),
        (ADVANCED, {LimiterParamKeys.CEILING: -3.0}),
        LOUD,
    ),
    (NodeIds.COMP, (ADVANCED, COMP), (ADVANCED, {CompressorParamKeys.THRESH: -40.0}), LOUD),
    (NodeIds.COMP, (ADVANCED, COMP), (ADVANCED, {CompressorParamKeys.RATIO: 20.0}), LOUD),
    (
        NodeIds.COMP,
        (ADVANCED, {**COMP, CompressorParamKeys.MAKEUP: CompressorConstants.MIN_MAKEUP_DB}),
        (ADVANCED, {CompressorParamKeys.MAKEUP: CompressorConstants.MAX_MAKEUP_DB}),
        LOUD,
    ),
    (
        NodeIds.COMP,
        (ADVANCED, {**COMP, CompressorParamKeys.MAKEUP: CompressorConstants.MAX_MAKEUP_DB}),
        (ADVANCED, {CompressorParamKeys.MAKEUP: CompressorConstants.MIN_MAKEUP_DB}),
        LOUD,
    ),
    (NodeIds.COMP, (ADVANCED, COMP), (ADVANCED, {CompressorParamKeys.DETECT_MODE: "Peak"}), LOUD),
    (
        NodeIds.COMP,
        (ADVANCED, {**COMP, CompressorParamKeys.DETECT_MODE: "Peak"}),
        (ADVANCED, {CompressorParamKeys.DETECT_MODE: "RMS"}),
        LOUD,
    ),
    (NodeIds.COMP, (BASIC, NO_WHISPER), (BASIC, WHISPER), QUIET),
    (NodeIds.COMP, (BASIC, WHISPER), (BASIC, NO_WHISPER), QUIET),
    (NodeIds.COMP, (BASIC, MIDDLE), (BASIC, LOWEST), LOUD),
    (NodeIds.COMP, (BASIC, LOWEST), (BASIC, MIDDLE), LOUD),
    (NodeIds.COMP, (BASIC, WHISPER), (ADVANCED, {}), QUIET),
    (NodeIds.COMP, (ADVANCED, WHISPER), (BASIC, {}), QUIET),
)


class TestDynamicsSettingChanges:
    """A tone below 200 Hz runs; anything above 1 kHz in the output is a click."""

    BEFORE_S: float = 1.0
    AFTER_S: float = 2.0
    MEASURED_S: float = 0.5
    LEVEL_TOLERANCE_DB: float = 0.1
    # Less than this and the change would not have been worth a glide.
    AUDIBLE_CHANGE_DB: float = 1.0

    @staticmethod
    def c_Apply(node: AudioNode, setup: Setup) -> bool:
        """Set the mode and the settings as one change of the dialog does."""
        try:
            mode, settings = setup
            assert node.m_set_config_mode(mode)
            assert node.m_apply_parameter_batch(settings).m_is_ok()
            return True
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Render(
        cls,
        node_id: str,
        setups: tuple[Setup, ...],
        change: Setup | None,
        sound: np.ndarray,
        block: int,
        change_block: int,
    ) -> np.ndarray:
        """Play the sound through a node with these setups; `change` comes in the middle."""
        try:
            node = BypassProbe.s_Node(node_id, {})
            for setup in setups:
                cls.c_Apply(node, setup)

            def on_block(index: int) -> bool:
                """Change the settings while the sound runs."""
                try:
                    return index != change_block or change is None or cls.c_Apply(node, change)
                except Exception:
                    raise
                finally:
                    pass

            out = HpfClickMeter.s_RunBlocks(node.m_process, sound, block, on_block)
            assert node.m_get_fault_state().m_get_total_failures() == 0
            return out
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    @pytest.mark.parametrize("change", TIMING_CHANGES)
    def test_new_limiter_times_do_not_tick(self, change: Setup, block: int) -> None:
        """QUALITY-R4-52: a deep tone below the ceiling fades out and back without a click."""
        try:
            change_block = BypassProbe.s_Blocks(self.MEASURED_S, block)
            start = change_block * block
            before: tuple[Setup, ...] = ((change[0], {}),)
            for phase in range(BypassTestConstants.PHASES):
                sound = LOUD * HpfClickMeter.s_LowBandSignal(
                    BypassTestConstants.FS, 2 * start, phase, BypassTestConstants.PHASES
                )
                moved = self.c_Render(NodeIds.LIMITER, before, change, sound, block, change_block)
                click = BypassProbe.s_ClickDbfs(moved, start, moved.shape[0])
                assert click <= BypassTestConstants.MAX_CLICK_DBFS, click
                still = self.c_Render(NodeIds.LIMITER, before, None, sound, block, change_block)
                assert not np.array_equal(moved, still), "nothing changed"
                ceiling_db = LimiterConstants.DEFAULT_CEILING_DB
                assert TruePeakProbe.s_AssertCeiling(moved, ceiling_db, 0.02)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    @pytest.mark.parametrize(("node_id", "before", "change", "level"), CASES)
    def test_a_change_is_click_free_and_arrives(
        self, node_id: str, before: Setup, change: Setup, level: float, block: int
    ) -> None:
        """No click, and in the end the level of a node that was set like this from the start."""
        try:
            change_block = BypassProbe.s_Blocks(self.BEFORE_S, block)
            start = change_block * block
            total = start + BypassProbe.s_Blocks(self.AFTER_S, block) * block
            sound = level * HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
            )
            moved = self.c_Render(node_id, (before,), change, sound, block, change_block)
            click = BypassProbe.s_ClickDbfs(moved, start, total)
            assert click <= BypassTestConstants.MAX_CLICK_DBFS, click

            wanted = self.c_Render(node_id, (before, change), None, sound, block, change_block)
            unmoved = self.c_Render(node_id, (before,), None, sound, block, change_block)
            end = slice(total - round(self.MEASURED_S * BypassTestConstants.FS), total)
            levels = [
                DspUnitConverter.s_LinearToDb(float(np.sqrt(np.mean(np.square(out[end])))))
                for out in (moved, wanted, unmoved)
            ]
            assert abs(levels[0] - levels[1]) <= self.LEVEL_TOLERANCE_DB, levels
            assert abs(levels[1] - levels[2]) >= self.AUDIBLE_CHANGE_DB, "nothing changed"
            if node_id == NodeIds.LIMITER:
                old, new = (setup[1][LimiterParamKeys.CEILING] for setup in (before, change))
                assert isinstance(old, float) and isinstance(new, float)
                assert TruePeakProbe.s_AssertCeiling(moved, max(old, new), 0.05)
                assert TruePeakProbe.s_AssertCeiling(moved[end], new, 0.05)
        except Exception:
            raise
        finally:
            pass
