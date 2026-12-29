"""M10 S9: HTTP contract for the high-pass filter node (skips until HighPassFilterNode exists)."""

from pathlib import Path

from src.dsp_nodes.highpass import HpfParamKeys
from tests.support.m10_hpf_test_constants import M10HpfTestConstants as K
from tests.support.m11_gate_api_harness import M11GateApiHarness


class TestM10HpfApi:
    """T-API-01..02."""

    def test_t_api_01_test_env_chain_includes_hpf(self, tmp_path: Path) -> None:
        """T-API-01: --test-env boot places hpf after gate and before comp with default params."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, graph = h.m_request_json("GET", "/api/graph")
            assert code == 200
            ids = graph["data"]["ordered_ids"]
            assert "hpf" in ids and ids.index("gate") < ids.index("hpf") < ids.index("comp")
            code_n, node = h.m_request_json("GET", "/api/nodes/hpf")
            assert code_n == 200
            params = node["data"]["params"]
            assert params[HpfParamKeys.CUTOFF] == K.DEFAULT_CUTOFF_HZ
            assert params[HpfParamKeys.SLOPE] == K.DEFAULT_SLOPE
            assert params[HpfParamKeys.Q_FACTOR] == K.DEFAULT_Q
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_t_api_02_put_preview_and_rollback(self, tmp_path: Path) -> None:
        """T-API-02: PUT updates; preview not persisted; invalid payloads -> 400, unchanged."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, resp = h.m_request_json(
                "PUT", "/api/nodes/hpf", {"preview": True, "params": {HpfParamKeys.CUTOFF: 110.0}}
            )
            assert code == 200 and resp["data"]["params"][HpfParamKeys.CUTOFF] == 110.0
            assert h.m_state_store.m_get_sync_status().m_is_dirty() is False
            code, resp = h.m_request_json(
                "PUT",
                "/api/nodes/hpf",
                {
                    "preview": False,
                    "mode": "adv",
                    "params": {
                        HpfParamKeys.CUTOFF: 120.0,
                        HpfParamKeys.SLOPE: "24 dB/oct",
                        HpfParamKeys.Q_FACTOR: 1.5,
                    },
                },
            )
            assert code == 200
            bad_payloads: list[dict[str, object] | str] = [
                {"params": {HpfParamKeys.CUTOFF: 10.0}},
                {"params": {HpfParamKeys.CUTOFF: True}},
                {"params": {HpfParamKeys.SLOPE: "36 dB/oct"}},
                {"params": {HpfParamKeys.Q_FACTOR: 3.0}},
                '{"params": {"cutoff": NaN}}',
            ]
            for bad in bad_payloads:
                assert h.m_request_json("PUT", "/api/nodes/hpf", bad)[0] == 400, bad
            _, cur = h.m_request_json("GET", "/api/nodes/hpf")
            p = cur["data"]["params"]
            assert (
                p[HpfParamKeys.CUTOFF] == 120.0
                and p[HpfParamKeys.SLOPE] == "24 dB/oct"
                and p[HpfParamKeys.Q_FACTOR] == 1.5
            )
        except Exception:
            raise
        finally:
            h.m_shutdown()
