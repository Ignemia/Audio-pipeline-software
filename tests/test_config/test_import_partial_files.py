"""A file that names only a few settings changes those, and the report tells the truth."""

import pytest

from src.config import (
    DefaultSettingsFactory,
    ImportAction,
    ImportReportJsonKeys,
    NodePosition2D,
    SettingsImportConstants,
    SettingsJsonKeys,
    UsageProfile,
    UserSettingsDocument,
)
from src.dsp_core import NodeIds
from src.dsp_graph import GraphConstants, GraphEdge
from src.dsp_nodes.denoise import DenoiseParamKeys
from tests.support.import_loader_constants import ImportLoaderConstants
from tests.support.loader_probe import LoaderProbe


class TestImportPartialFiles:
    """What a partial file does to the settings the user already has."""

    @staticmethod
    def c_Settings(node_id: str, params: dict[str, object]) -> UserSettingsDocument:
        """Return the default settings with these values on one node."""
        try:
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            nodes = document.m_get_nodes()
            nodes[node_id] = nodes[node_id].m_with_updates(params=params)
            return document.m_with_updates(nodes=nodes)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("version", "node_id", "mine", "named", "expected"),
        [
            (2, NodeIds.GATE, {"attack": 7.0}, {"thresh": -33.0}, {"thresh": -33.0}),
            (3, NodeIds.COMP, {"knee": 9.0}, {"ratio": 4.0}, {"ratio": 4.0}),
            (3, NodeIds.LIMITER, {"holdMs": 2.0}, {"ceiling": -3.0}, {"ceiling": -3.0}),
            (4, NodeIds.DENOISE, {"device": "cpu"}, {"limit": 20.0}, {"limit": 20.0}),
            (4, NodeIds.DENOISE, {"device": "cpu"}, {"model": "RNNoise"}, {"model": "auto"}),
            (
                5,
                NodeIds.DENOISE,
                {"stabilityMs": 10.0},
                {"model": "inworld", "adapter": 1},
                {"model": "inworld", "device": "gpu"},
            ),
        ],
    )
    def test_an_older_file_changes_only_the_parameters_it_names(
        self,
        version: int,
        node_id: str,
        mine: dict[str, object],
        named: dict[str, object],
        expected: dict[str, object],
    ) -> None:
        """The defaults of an upgrade do not replace the values of the user."""
        try:
            current = self.c_Settings(node_id, mine)
            before = current.m_get_nodes()[node_id].m_get_params()

            probe = LoaderProbe(
                current, {"schema_version": version, "nodes": {node_id: {"params": named}}}
            )

            assert probe.m_get_params(node_id) == {**before, **expected}
            applied = {path.rsplit(".", 1)[1] for path in probe.m_get_paths(ImportAction.APPLIED)}
            assert applied == set(expected)
        except Exception:
            raise
        finally:
            pass

    def test_an_older_curve_still_gets_the_parts_it_needs(self) -> None:
        """Bands, slopes and curve type are one curve, so the upgrade completes it."""
        try:
            gains = [1.0] * 5
            probe = LoaderProbe(
                self.c_Settings(NodeIds.EQ, {}),
                {
                    "schema_version": 6,
                    "nodes": {
                        "eq": {
                            "params": {
                                "bandCount": 5,
                                "frequencies": [100.0, 400.0, 1000.0, 3000.0, 9000.0],
                                "gains": gains,
                            }
                        }
                    },
                },
            )
            params = probe.m_get_params(NodeIds.EQ)
            assert params["gains"] == gains
            assert params["slopes"] == [0.0] * 5
            assert probe.m_get_count(ImportAction.REJECTED) == 0
        except Exception:
            raise
        finally:
            pass

    def test_an_older_file_keeps_the_answer_and_the_places_it_does_not_name(self) -> None:
        """The first-start answer and the other cards stay as the user has them."""
        try:
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            answered = (
                document.m_get_global_settings()
                .m_with_updates({"usage_profile": UsageProfile.MEETINGS.value})
                .m_get_data()
            )
            assert answered is not None
            moved = {**document.m_get_node_positions(), "node-eq": NodePosition2D(33.0, 44.0)}
            current = document.m_with_updates(global_settings=answered, node_positions=moved)

            probe = LoaderProbe(
                current,
                {
                    "schema_version": 5,
                    "global": {"sample_rate": 48000},
                    "layout": {
                        "node_positions": {
                            "node-gate": {"x": 40.0, "y": 70.0},
                            "node-aec": {"x": 41.0, "y": 71.0},
                        }
                    },
                },
            )

            merged = probe.m_get_document()
            assert merged is not None
            profile = merged.m_get_global_settings().m_get_usage_profile()
            assert profile == UsageProfile.MEETINGS
            assert merged.m_get_node_positions()["node-eq"].m_to_dict() == {"x": 33.0, "y": 44.0}
            reported = [
                path.split(".")[2]
                for path in probe.m_get_paths(ImportAction.APPLIED)
                if path.startswith("layout")
            ]
            assert set(reported) == {"node-gate", "node-aec"}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("edges", [{}, {"edges": "none"}])
    def test_nodes_without_wiring_never_leave_a_hidden_node_in_the_chain(
        self, edges: dict[str, object]
    ) -> None:
        """Taking a node out of the chain needs new wires, so the canvas stays as it is."""
        try:
            chain = [NodeIds.INPUT, NodeIds.GATE, NodeIds.EQ, NodeIds.OUTPUT]
            current = DefaultSettingsFactory.s_CreateDefaultDocument().m_with_updates(
                active_nodes=chain, edges=GraphEdge.s_Chain(chain)
            )

            probe = LoaderProbe(
                current, {"graph": {"active_nodes": [NodeIds.INPUT, NodeIds.OUTPUT], **edges}}
            )

            merged = probe.m_get_document()
            assert merged is not None
            assert merged.m_get_active_nodes() == current.m_get_active_nodes()
            assert merged.m_get_edges() == current.m_get_edges()
            assert "graph.active_nodes" in probe.m_get_paths(ImportAction.REJECTED)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("target_id", [ImportLoaderConstants.GHOST_NODE_ID, NodeIds.LIMITER])
    def test_a_chain_cut_by_refused_wires_keeps_the_current_one(self, target_id: str) -> None:
        """A node this app does not have, or one missing on the canvas, muted the output."""
        try:
            current = DefaultSettingsFactory.s_CreateDefaultDocument()
            canvas = [NodeIds.INPUT, NodeIds.GATE, NodeIds.OUTPUT]
            wires = GraphEdge.s_Chain([NodeIds.INPUT, NodeIds.GATE, target_id, NodeIds.OUTPUT])
            section = {"active_nodes": canvas, "edges": [wire.m_to_dict() for wire in wires]}

            probe = LoaderProbe(current, {"graph": section})

            merged = probe.m_get_document()
            assert merged is not None
            assert merged.m_get_active_nodes() == current.m_get_active_nodes()
            assert merged.m_get_edges() == current.m_get_edges()
            assert probe.m_get_count(ImportAction.APPLIED) == 0
            refused = probe.m_get_actions(ImportAction.REJECTED)[-1]
            assert refused[ImportReportJsonKeys.PATH] == "graph.edges"
            assert refused[ImportReportJsonKeys.REASON] == SettingsImportConstants.MSG_EDGES_CUT_OFF
        except Exception:
            raise
        finally:
            pass

    def test_an_open_chain_of_the_file_itself_is_taken(self) -> None:
        """Nothing was refused: the user saved the wiring like this."""
        try:
            wires = GraphEdge.s_Chain([NodeIds.INPUT, NodeIds.GATE])
            probe = LoaderProbe(
                DefaultSettingsFactory.s_CreateDefaultDocument(),
                {"graph": {"edges": [wire.m_to_dict() for wire in wires]}},
            )
            merged = probe.m_get_document()
            assert merged is not None
            assert list(merged.m_get_edges()) == wires
        except Exception:
            raise
        finally:
            pass

    def test_nodes_without_wiring_drop_the_wires_of_a_removed_side_branch(self) -> None:
        """The voice still reaches the output, so the new canvas is taken over."""
        try:
            chain = [NodeIds.INPUT, NodeIds.GATE, NodeIds.OUTPUT]
            wires = GraphEdge.s_Chain(chain)
            current = DefaultSettingsFactory.s_CreateDefaultDocument().m_with_updates(
                active_nodes=[*chain, NodeIds.EQ],
                edges=[*wires, GraphEdge(NodeIds.GATE, NodeIds.EQ)],
            )

            probe = LoaderProbe(current, {"graph": {"active_nodes": chain}})

            merged = probe.m_get_document()
            assert merged is not None
            assert set(merged.m_get_active_nodes()) == set(chain)
            assert list(merged.m_get_edges()) == wires
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("device", "expected", "action"),
        [
            ("my graphics card", "cpu", ImportAction.REJECTED),
            ("", "cpu", ImportAction.REJECTED),
            (" auto ", "auto", ImportAction.APPLIED),
        ],
    )
    def test_only_a_known_denoise_device_replaces_the_current_one(
        self, device: str, expected: str, action: ImportAction
    ) -> None:
        """The node refuses any other name, which would clear the choice of the user."""
        try:
            probe = LoaderProbe(
                self.c_Settings(NodeIds.DENOISE, {DenoiseParamKeys.DEVICE: "cpu"}),
                {"nodes": {"denoise": {"params": {"device": device}}}},
            )
            assert probe.m_get_params(NodeIds.DENOISE)[DenoiseParamKeys.DEVICE] == expected
            assert probe.m_get_count(action) == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_node_without_input_loses_its_wire_alone(self) -> None:
        """The graph refuses such a wiring as a whole, so the default chain took its place."""
        try:
            edges = [
                {"source_id": "input", "target_id": "anc_filter", "target_port": "anc"},
                {"source_id": "gate", "target_id": "anc_filter"},
                {"source_id": "anc_filter", "target_id": "output"},
            ]
            result = LoaderProbe(
                DefaultSettingsFactory.s_CreateDefaultDocument(),
                {
                    SettingsJsonKeys.GRAPH: {
                        "active_nodes": ["input", "gate", "anc_filter", "output"],
                        "edges": edges,
                    }
                }
            )
            document = result.m_get_document()
            assert document is not None
            kept = [(e.m_source_id, e.m_target_id) for e in document.m_get_edges()]
            assert kept == [("input", "anc_filter"), ("anc_filter", "output")]
            (rejected,) = result.m_get_actions(ImportAction.REJECTED)
            reason = str(rejected[ImportReportJsonKeys.REASON])
            assert reason.startswith(GraphConstants.MSG_NODE_WITHOUT_INPUT)
        except Exception:
            raise
        finally:
            pass
