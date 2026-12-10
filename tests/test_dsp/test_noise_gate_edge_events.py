"""Noise gate pushes GATE_OPENED / GATE_CLOSED real-time events on state edges."""

import numpy as np

from src.dsp_core import DspEventCode, DspLog
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode

RATE = 48000
BLOCK = 256


class TestNoiseGateEdgeEvents:
    """Edges are reported once each, in order, with the envelope and the open threshold."""

    def test_open_and_close_edges_are_reported_in_order(self) -> None:
        """Silence -> loud tone -> silence gives exactly one OPENED then one CLOSED event."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(100_000)
            node = NoiseGateNode(sample_rate=RATE)
            params: dict[str, object] = {
                GateParamKeys.THRESH: -30.0,
                GateParamKeys.CLOSE_THRESH: -36.0,
                GateParamKeys.ATTACK: 0.5,
                GateParamKeys.HOLD: 20.0,
                GateParamKeys.RELEASE: 20.0,
                GateParamKeys.FLOOR: -80.0,
                GateParamKeys.DETECT_MODE: "Peak",
                GateParamKeys.SIDECHAIN_ENABLED: False,
                GateParamKeys.AUTO_FLOOR_MARGIN: False,
            }
            for key, value in params.items():
                assert node.m_set_parameter(key, value).m_is_ok(), key
            t = np.arange(BLOCK) / RATE
            tone = (0.5 * np.sin(2 * np.pi * 1000.0 * t)).astype(np.float32)
            silence = np.zeros(BLOCK, dtype=np.float32)
            for _ in range(20):
                node.m_process(silence)
            for _ in range(10):
                node.m_process(tone)
            for _ in range(60):
                node.m_process(silence)
            events = [e for e in ring.m_drain(1000) if e[0] in (4, 5)]
            assert [e[0] for e in events] == [
                int(DspEventCode.GATE_OPENED),
                int(DspEventCode.GATE_CLOSED),
            ]
            opened = events[0]
            assert opened[1] == node.m_log_slot
            assert opened[2] > -30.0 and opened[3] == -30.0
        except Exception:
            raise
        finally:
            DspLog.s_GetEventRing().m_drain(100_000)
