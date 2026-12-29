"""Answers of the audition, node, edge, monitor and loopback routes to requests they refuse."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from src.api.api_response_keys import ApiResponseKeys
from src.api.controller_constants import ControllerConstants
from src.dsp_graph.audition_constants import AuditionConstants
from tests.support.m11_gate_api_harness import M11GateApiHarness

EDGES = "/api/graph/edges"
AUDITION = "/api/audition"
MONITOR = "/api/monitor"
LOOPBACK = "/api/audio/loopback"


class TestGraphAndEngineRefusalsApi:
    """Status and message of each refused request on a live loopback server."""

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test."""
        started = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            self.m_harness: M11GateApiHarness = started
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    @pytest.mark.parametrize(
        ("method", "path", "body", "status", "message"),
        [
            ("GET", "/api/nodes/ghost", None, 404, "Node 'ghost' not found"),
            ("POST", EDGES, {}, 400, ControllerConstants.MSG_EDGES_LIST_REQ),
            ("POST", EDGES, {"edges": "gate"}, 400, ControllerConstants.MSG_EDGES_LIST_REQ),
            ("POST", EDGES, {"edges": ["gate"]}, 400, ControllerConstants.MSG_EDGE_OBJ_REQ),
            ("POST", AUDITION, {}, 400, ControllerConstants.MSG_AUDITION_ARG_REQ),
            (
                "POST", AUDITION, {"selected_node_ids": "gate"}, 400,
                ControllerConstants.MSG_AUDITION_ARG_REQ,
            ),
            (
                "POST", AUDITION, {"selected_node_ids": ["gate"], "mode": "loud"}, 400,
                AuditionConstants.MSG_INVALID_AUDITION_MODE,
            ),
            (
                "POST", AUDITION, {"selected_node_ids": ["gate"], "mode": "output"}, 400,
                AuditionConstants.MSG_AUDITION_MODE_MISMATCH,
            ),
            ("POST", MONITOR, {}, 400, ControllerConstants.MSG_MONITOR_FLAG_REQ),
            ("POST", MONITOR, {"enabled": "yes"}, 400, ControllerConstants.MSG_MONITOR_FLAG_REQ),
            ("POST", LOOPBACK, {"enabled": 1}, 400, ControllerConstants.MSG_MONITOR_FLAG_REQ),
            ("POST", LOOPBACK, {"device_id": 3}, 400, ControllerConstants.MSG_DEVICE_ID_STR_REQ),
        ],
    )  # fmt: skip
    def test_refused_request(
        self,
        method: str,
        path: str,
        body: dict[str, object] | None,
        status: int,
        message: str,
    ) -> None:
        """The route answers with this status and message."""
        try:
            got, reply = self.m_harness.m_request_json(method, path, body)
            assert (got, reply["message"]) == (status, message)
        except Exception:
            raise
        finally:
            pass

    def test_audition_query_returns_the_selection_in_force(self) -> None:
        """GET returns what the last POST selected."""
        try:
            harness = self.m_harness
            code, posted = harness.m_request_json(
                "POST", AUDITION, {"selected_node_ids": ["gate"]}
            )
            assert code == 200, posted
            code, reply = harness.m_request_json("GET", AUDITION)
            assert (code, reply["message"]) == (200, ControllerConstants.MSG_AUDITION_STATE)
            assert reply["data"] == posted["data"]
            assert reply["data"][ApiResponseKeys.SELECTED_NODE_IDS] == ["gate"]
        except Exception:
            raise
        finally:
            pass
