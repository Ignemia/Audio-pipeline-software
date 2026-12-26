"""M14 T09: the eq node over HTTP (EQ-R5, U4, 8.6)."""

from pathlib import Path
from typing import Any

import numpy as np

from tests.support.implemented_env_api_harness import ImplementedEnvApiHarness


class TestEqApi:
    """Response report, update and rejection."""

    def test_node_is_available_and_reports_its_response(self, tmp_path: Path) -> None:
        """8.6: flat by default; a boost shows in the report; bad input changes nothing."""
        try:
            h = ImplementedEnvApiHarness(tmp_path / "cfg", tmp_path / "rec")
            try:
                code, node = h.m_request_json("GET", "/api/nodes/eq")
                assert code == 200
                data: Any = node["data"]
                assert data["params"]["gains"] == [0.0] * 10
                report = data["response"]
                count = len(report["freqs_hz"])
                assert count >= 100
                assert len(report["target_db"]) == len(report["response_db"]) == count
                assert report["removed"] == []

                gains = [12.0 if i == 5 else 0.0 for i in range(10)]
                code, node = h.m_request_json("PUT", "/api/nodes/eq", {"params": {"gains": gains}})
                assert code == 200
                report = node["data"]["response"]
                at_1k = np.interp(1000.0, report["freqs_hz"], report["response_db"])
                assert abs(at_1k - 12.0) <= 1.0

                code, _ = h.m_request_json(
                    "PUT", "/api/nodes/eq", {"params": {"gains": [19.0] * 10}}
                )
                assert code == 400
                _, node = h.m_request_json("GET", "/api/nodes/eq")
                assert node["data"]["params"]["gains"] == gains
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass
