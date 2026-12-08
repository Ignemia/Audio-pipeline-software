"""M13 webapp contract: speech_gate is a standalone, placeable node driven by the panel payload."""

from pathlib import Path

from src.dsp_core import NodeIds
from tests.support.m11_gate_api_harness import M11GateApiHarness

PANEL_STATE: dict[str, object] = {
    "mode": "basic",
    "preset": "custom",
    "sensitivity": 70,
    "gateMode": "gate",
    "failPolicy": "fail_open",
    "backend": "heuristic",
    "onThresh": 0.38,
    "offThresh": 0.23,
    "onsetMs": 0,
    "hangoverMs": 300,
    "minHoldMs": 150,
    "singingOpensGate": True,
    "pttReleaseAlign": True,
    "lookaheadMs": 100,
    "attackMs": 5,
    "releaseMs": 40,
    "smoothMs": 20,
    "floorDb": -120,
    "minLevelDb": -42,
    "modelPath": "",
    "bypassed": False,
    "_activePreset": None,
}

CHAIN_WITH_SPEECH_GATE: list[str] = [
    "input",
    "aec",
    "gate",
    NodeIds.SPEECH_GATE,
    "hpf",
    "comp",
    "limiter",
    "output",
]


class TestSpeechGateNodeApi:
    """The node can be added from "+ Add Filter" and configured from PanelSpeechGate."""

    @staticmethod
    def s_Edges(chain: list[str]) -> list[dict[str, object]]:
        """Webapp edgesPayload(): DOM ids, pin-out -> pin-in."""
        try:
            return [
                {
                    "id": f"e_{i}",
                    "fromNode": f"node-{a.replace('_', '-')}",
                    "fromPin": "pin-out",
                    "toNode": f"node-{b.replace('_', '-')}",
                    "toPin": "pin-in",
                }
                for i, (a, b) in enumerate(zip(chain, chain[1:], strict=False))
            ]
        except Exception:
            raise
        finally:
            pass

    def test_add_node_between_gate_and_hpf_and_apply_panel_state(self, tmp_path: Path) -> None:
        """POST /api/graph/edges inserts it; PUT /api/nodes/speech_gate accepts the panel state."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code_e, edge_resp = h.m_request_json(
                "POST",
                "/api/graph/edges",
                {
                    "edges": self.s_Edges(CHAIN_WITH_SPEECH_GATE),
                    "active_nodes": CHAIN_WITH_SPEECH_GATE,
                },
            )
            assert code_e == 200, edge_resp
            code_g, graph_resp = h.m_request_json("GET", "/api/graph")
            assert code_g == 200
            assert graph_resp["data"]["ordered_ids"] == CHAIN_WITH_SPEECH_GATE

            code_p, put_resp = h.m_request_json(
                "PUT",
                f"/api/nodes/{NodeIds.SPEECH_GATE}",
                {
                    "bypassed": False,
                    "mode": "basic",
                    "active_preset": None,
                    "preview": False,
                    "params": PANEL_STATE,
                },
            )
            assert code_p == 200, put_resp
            code_n, node_resp = h.m_request_json("GET", f"/api/nodes/{NodeIds.SPEECH_GATE}")
            assert code_n == 200
            params = node_resp["data"]["params"]
            assert params["backend"] == "heuristic"
            assert params["lookaheadMs"] == 100
            assert params["singingOpensGate"] is True
            assert float(params["minLevelDb"]) == -42.0
            assert abs(float(params["onThresh"]) - 0.38) < 1e-6
            assert abs(float(params["offThresh"]) - 0.23) < 1e-6
        except Exception:
            raise
        finally:
            h.m_shutdown()
