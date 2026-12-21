"""Output ports of cables survive the API, saving, loading and import (FP1-I-04)."""

import json
from pathlib import Path

from src.api import GraphEdgeParser
from src.config import DefaultSettingsFactory, SettingsJsonKeys, UserSettingsDocument
from src.dsp_core import NodeIds, OutputPortRole
from src.dsp_graph import GraphEdge, GraphJsonKeys
from tests.support.loader_probe import LoaderProbe
from tests.support.persistent_api_harness import PersistentApiHarness

PORT = OutputPortRole.FORMANT_2


class TestGraphEdgeSourcePort:
    """A cable remembers the output it starts from; files without a port mean MAIN."""

    def test_parser_round_trip_default_and_rejection(self) -> None:
        """Known ports parse back equal, a missing port is MAIN, an unknown one is an error."""
        try:
            for port in OutputPortRole:
                edge = GraphEdge("hpf", "comp", source_port=port)
                parsed = GraphEdgeParser.s_Parse(edge.m_to_dict())
                assert parsed.m_is_ok()
                assert parsed.m_get_data() == edge
            old_file_edge = {GraphJsonKeys.SOURCE_ID: "hpf", GraphJsonKeys.TARGET_ID: "comp"}
            loaded = GraphEdgeParser.s_Parse(old_file_edge).m_get_data()
            assert loaded is not None
            assert loaded.m_get_source_port() == OutputPortRole.MAIN
            for bad in ("formant_9", "", 7, None):
                bad_edge = {**old_file_edge, GraphJsonKeys.SOURCE_PORT: bad}
                assert GraphEdgeParser.s_Parse(bad_edge).m_is_err(), bad
        except Exception:
            raise
        finally:
            pass

    def test_ports_make_edges_different(self) -> None:
        """Two cables between the same nodes from different outputs are two cables."""
        try:
            main = GraphEdge("hpf", "comp")
            formant = GraphEdge("hpf", "comp", source_port=PORT)
            assert main != formant
            assert len({main, formant, GraphEdge("hpf", "comp")}) == 2
        except Exception:
            raise
        finally:
            pass

    def test_saved_and_imported_settings_keep_the_port(self) -> None:
        """Saving to JSON and loading, or importing the file, keeps both cables and ports."""
        try:
            base = DefaultSettingsFactory.s_CreateDefaultDocument()
            extra = GraphEdge(NodeIds.HPF, NodeIds.COMP, source_port=PORT)
            document = base.m_with_updates(edges=[*base.m_get_edges(), extra])
            payload = json.loads(json.dumps(document.m_to_dict()))
            loaded = UserSettingsDocument.s_FromDict(payload)
            restored = getattr(loaded, "m_get_data", lambda: loaded)()
            assert isinstance(restored, UserSettingsDocument)
            assert extra in restored.m_get_edges()
            imported = LoaderProbe(base, payload).m_get_document()
            assert imported is not None
            assert extra in imported.m_get_edges()
            for item in payload[SettingsJsonKeys.GRAPH][SettingsJsonKeys.EDGES]:
                item.pop(GraphJsonKeys.SOURCE_PORT)
            old = UserSettingsDocument.s_FromDict(payload)
            old_document = getattr(old, "m_get_data", lambda: old)()
            assert isinstance(old_document, UserSettingsDocument)
            ports = {edge.m_get_source_port() for edge in old_document.m_get_edges()}
            assert ports == {OutputPortRole.MAIN}
        except Exception:
            raise
        finally:
            pass

    def test_api_rejects_ports_a_node_does_not_have(self, tmp_path: Path) -> None:
        """POST /api/graph/edges refuses a missing or unknown port and keeps the old wiring."""
        try:
            harness = PersistentApiHarness(tmp_path / "config", tmp_path / "rec")
            try:
                _, before = harness.m_request_json("GET", "/api/graph")
                edges = before["data"][GraphJsonKeys.EDGES]
                assert {edge[GraphJsonKeys.SOURCE_PORT] for edge in edges} == {"main"}
                for bad_port in (PORT.value, "nonsense"):
                    bad = [{**edges[0], GraphJsonKeys.SOURCE_PORT: bad_port}, *edges[1:]]
                    status, _ = harness.m_request_json(
                        "POST", "/api/graph/edges", {GraphJsonKeys.EDGES: bad}
                    )
                    assert status == 400
                _, after = harness.m_request_json("GET", "/api/graph")
                assert after["data"][GraphJsonKeys.EDGES] == edges
            finally:
                harness.m_shutdown()
        except Exception:
            raise
        finally:
            pass
