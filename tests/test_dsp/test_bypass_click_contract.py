"""Task 10-002 (KD-021): switching a real node off and on is click-free and replays nothing.

A new node with audible processing joins by adding a row to BypassTestConstants.NODE_CASES.
"""

import numpy as np
import pytest

from src.dsp_core import HardBypassSwitch, NodeIds
from src.dsp_math import BypassCrossfader
from src.dsp_nodes.gate import GateState, NoiseGateNode
from src.dsp_nodes.highpass import HpfParamKeys
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants as B
from tests.support.hpf_click_meter import HpfClickMeter
from tests.support.hpf_response_probe import HpfResponseProbe


class TestBypassClickContract:
    """T-BYP-14..19 and T-BYP-22."""

    @pytest.mark.parametrize("block", B.BLOCKS)
    @pytest.mark.parametrize(("node_id", "params"), B.NODE_CASES)
    def test_t_byp_14_switching_is_click_free(
        self, node_id: str, params: dict[str, object], block: int
    ) -> None:
        """T-BYP-14: energy above 1 kHz stays <= -50 dBFS while switching off and on."""
        try:
            for phase in range(0, B.PHASES, 2 if block < B.BLOCK else 1):
                clicks = BypassProbe.s_SwitchClicks(
                    BypassProbe.s_Node(node_id, params), block, phase
                )
                assert max(clicks) <= B.MAX_CLICK_DBFS, (phase, clicks)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", B.BLOCKS)
    def test_t_byp_14_aec_with_speakers_playing_is_click_free(self, block: int) -> None:
        """T-BYP-14: the same limit while the canceller receives a running speaker signal."""
        try:
            for phase in range(0, B.PHASES, 2 if block < B.BLOCK else 1):
                clicks = BypassProbe.s_SwitchClicks(
                    BypassProbe.s_Node(NodeIds.AEC, {}), block, phase, with_speaker=True
                )
                assert max(clicks) <= B.MAX_CLICK_DBFS, (phase, clicks)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", B.BLOCKS)
    @pytest.mark.parametrize(("node_id", "params"), B.SILENT_CASES)
    def test_t_byp_15_silence_after_bypass_stays_silent(
        self, node_id: str, params: dict[str, object], block: int
    ) -> None:
        """T-BYP-15: a node that comes back into silence does not replay old sound."""
        try:
            peak = BypassProbe.s_SilentResumePeak(BypassProbe.s_Node(node_id, params), block)
            assert peak <= B.MAX_SILENT_PEAK, peak
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("lookahead_ms", [0.0, 5.0])
    def test_t_byp_16_open_gate_stays_open(self, lookahead_ms: float) -> None:
        """T-BYP-16: a gate that was open does not cut speech when it comes back."""
        try:
            node = BypassProbe.s_Node(NodeIds.GATE, {"lookaheadMs": lookahead_ms})
            assert isinstance(node, NoiseGateNode)
            off = BypassProbe.s_Blocks(B.WARM_S, B.BLOCK)
            on = off + BypassProbe.s_Blocks(B.BYPASS_S, B.BLOCK)
            x = BypassProbe.s_Speech((on + BypassProbe.s_Blocks(B.RESUME_S, B.BLOCK)) * B.BLOCK)
            y = BypassProbe.s_RunSwitched(node, x, B.BLOCK, {off: False, on: True})
            blended = on * B.BLOCK + B.BLOCK + B.FADE_48K
            assert BypassProbe.s_MinFrameRatio(y[blended:], x) >= B.MIN_SPEECH_RATIO
            assert node.m_get_gate_state() in (GateState.OPEN, GateState.HOLD)
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_17_aec_keeps_its_echo_model(self) -> None:
        """T-BYP-17: after a 2 s bypass the echo is cut again from the end of the fade on."""
        try:
            off = BypassProbe.s_Blocks(B.ECHO_CONVERGE_S, B.BLOCK)
            on = off + BypassProbe.s_Blocks(B.ECHO_BYPASS_S, B.BLOCK)
            total = (on + BypassProbe.s_Blocks(B.ECHO_TO_S, B.BLOCK)) * B.BLOCK
            ref, mic = BypassProbe.s_EchoPair(total)
            node = BypassProbe.s_Node(NodeIds.AEC, {})
            y = BypassProbe.s_RunSwitched(node, mic, B.BLOCK, {off: False, on: True}, ref)
            resumed = on * B.BLOCK
            faded = resumed + B.BLOCK + B.FADE_48K
            settled = resumed + round(B.ECHO_SETTLED_FROM_S * B.FS)
            early_end = resumed + round(B.ECHO_FROM_S * B.FS)
            for start, end, limit in (
                (faded, early_end, B.MAX_ECHO_EARLY_DB),
                (settled, early_end, B.MAX_ECHO_DB),
                (early_end, total, B.MAX_ECHO_DB),
            ):
                left = 10.0 * np.log10(
                    max(
                        float(np.mean(y[start:end] ** 2))
                        / float(np.mean(mic[start:end].astype(np.float64) ** 2)),
                        1e-12,
                    )
                )
                assert left <= limit, (start - resumed, end - resumed, left)
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_18_slope_changed_during_bypass_is_applied(self) -> None:
        """T-BYP-18: 18 -> 24 -> 6 dB/oct around a bypass ends at 6 dB/oct (with KD-020)."""
        try:
            node = BypassProbe.s_Node(NodeIds.HPF, {})
            node.m_process(np.zeros(B.BLOCK, dtype=np.float32))
            for slope in ("24 dB/oct", "6 dB/oct"):
                assert node.m_set_parameter(HpfParamKeys.SLOPE, slope).m_is_ok()
            node.m_set_enabled(False)
            for _ in range(4):
                node.m_process(np.zeros(B.BLOCK, dtype=np.float32))
            node.m_set_enabled(True)
            cutoff = float(str(node.m_get_parameter(HpfParamKeys.CUTOFF).m_get_data()))
            gain = HpfResponseProbe.s_MeasuredGainDb(node.m_process, cutoff / 2.0, B.FS, B.BLOCK)
            assert abs(gain - B.SLOPE_HALF_FC_DB) < B.SLOPE_TOL_DB, gain
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("period", B.TOGGLE_PERIODS)
    def test_t_byp_19_fast_toggling_is_click_free(self, period: int) -> None:
        """T-BYP-19: switching the high-pass every block or every third block never clicks."""
        try:
            blocks = BypassProbe.s_Blocks(2.0, B.BLOCK)
            warm = BypassProbe.s_Blocks(B.WARM_S, B.BLOCK)
            switches = {i: (i // period) % 2 == 0 for i in range(warm, blocks)}
            x = HpfClickMeter.s_LowBandSignal(B.FS, blocks * B.BLOCK, 1, B.PHASES)
            y = BypassProbe.s_RunSwitched(BypassProbe.s_Node(NodeIds.HPF, {}), x, B.BLOCK, switches)
            click = BypassProbe.s_ClickDbfs(y, warm * B.BLOCK, blocks * B.BLOCK)
            assert click <= B.MAX_CLICK_DBFS, click
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", B.CONTROL_IDS)
    def test_t_byp_22_the_meter_hears_a_hard_switch(self, node_id: str) -> None:
        """T-BYP-22: control: the same node with HardBypassSwitch fails the T-BYP-14 limit."""
        try:
            node = BypassProbe.s_Node(node_id, B.AUDIBLE_PARAMS.get(node_id, {}))
            assert node.m_install_bypass_transition(HardBypassSwitch())
            assert max(BypassProbe.s_SwitchClicks(node, B.BLOCK, 1)) > B.MAX_CLICK_DBFS
            assert node.m_install_bypass_transition(BypassCrossfader(B.FS))
            assert max(BypassProbe.s_SwitchClicks(node, B.BLOCK, 1)) <= B.MAX_CLICK_DBFS
        except Exception:
            raise
        finally:
            pass
