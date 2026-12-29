"""Answers of the audition, node, edge, monitor and loopback routes to requests they refuse."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from src.api.api_response_keys import ApiResponseKeys
from src.api.controller_constants import ControllerConstants
from src.audio import RecorderConstants
from src.common import RuntimeEnvironmentMode
from src.config import SettingsSchemaConstants
from src.config.graph_edge_parser_constants import GraphEdgeParserConstants
from src.dsp_graph import AuditionConstants, GraphConstants
from tests.support.api_harness import ApiHarness

EDGES = "/api/graph/edges"
AUDITION = "/api/audition"
MONITOR = "/api/monitor"
LOOPBACK = "/api/audio/loopback"
NODE = "/api/nodes/gate"
GLOBAL = "/api/global"
EDGE = {"source_id": "input", "target_id": "output"}
NOT_BOOL = ControllerConstants.MSG_FLAG_NOT_BOOL


class TestGraphAndEngineRefusalsApi:
    """Status and message of each refused request on a live loopback server."""

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test."""
        started = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            self.m_harness: ApiHarness = started
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    @pytest.mark.parametrize(
        ("method", "path", "body", "status", "message"),
        [
            ("GET", "/api/nodes/ghost", None, 404, GraphConstants.MSG_NODE_NOT_FOUND),
            (
                "GET", "/api/recordings/rec_1/audio/side", None, 404,
                RecorderConstants.MSG_TRACK_NOT_FOUND,
            ),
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
            ("PUT", NODE, {"enabled": "false"}, 400, NOT_BOOL.format(field="enabled")),
            ("PUT", NODE, {"bypassed": 1}, 400, NOT_BOOL.format(field="bypassed")),
            ("PUT", NODE, {"preview": "true"}, 400, NOT_BOOL.format(field="preview")),
            ("PUT", NODE, {"mode": 5}, 400, SettingsSchemaConstants.MSG_INVALID_APP_MODE),
            ("PUT", GLOBAL, {"monitor_enabled": 1}, 400, NOT_BOOL.format(field="monitor_enabled")),
            (
                "POST", EDGES, {"edges": [{**EDGE, "target_port": "side"}]}, 400,
                GraphEdgeParserConstants.MSG_EDGE_PORT.format(ports="main, anc"),
            ),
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

    @pytest.mark.parametrize("mode", list(RuntimeEnvironmentMode))
    def test_unknown_filter_is_refused_without_its_id(
        self, tmp_path: Path, mode: RuntimeEnvironmentMode
    ) -> None:
        """A change, a Solo or a wire of an unknown filter: "not found", and no internal id.

        NEW-76: with --test-env the Solo was refused as a filter that is still to come.
        """
        harness = ApiHarness(tmp_path / "mode_cfg", tmp_path / "mode_rec", mode)
        try:
            for method, path, body in (
                ("PUT", "/api/nodes/ghost", {}),
                ("POST", AUDITION, {"selected_node_ids": ["ghost"]}),
                ("POST", EDGES, {"edges": [{"fromNode": "node-input", "toNode": "node-ghost"}]}),
            ):
                code, reply = harness.m_request_json(method, path, body)
                assert (code, reply["message"]) == (404, GraphConstants.MSG_NODE_NOT_FOUND)
        except Exception:
            raise
        finally:
            harness.m_shutdown()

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
