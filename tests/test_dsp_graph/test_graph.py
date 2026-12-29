"""Unit tests for AudioGraphService, Kahn's topological sort, cycle rejection, and ANC fan-in."""

import pytest

from src.config import GraphEdgeParser
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, GraphConstants, GraphEdge, InputPortRole
from src.dsp_nodes.passthrough import PassthroughAudioNode


class TestAudioGraphService:
    """Verifies DAG compilation, rewiring, cycle rollback, orphan pruning, and DOM ID parsing."""

    @staticmethod
    def s_BuildGraphWithNodes(ids: tuple[str, ...]) -> AudioGraphService:
        """Create AudioGraphService pre-populated with Passthrough nodes."""
        try:
            graph = AudioGraphService()
            for nid in ids:
                assert graph.m_register_node(
                    PassthroughAudioNode(node_id=nid, name=nid.upper())
                ).m_is_ok()
            return graph
        except Exception:
            raise
        finally:
            pass

    def test_linear_chain_and_dynamic_rewire(self) -> None:
        """Verify topological order updates and version increments on graph rewire."""
        try:
            graph = self.s_BuildGraphWithNodes(("input", "gate", "eq", "comp", "output"))
            edges = [
                GraphEdge("input", "gate"),
                GraphEdge("gate", "eq"),
                GraphEdge("eq", "comp"),
                GraphEdge("comp", "output"),
            ]
            res = graph.m_replace_edges(edges)
            assert res.m_is_ok()
            plan = res.m_get_data()
            assert plan is not None
            assert plan.m_has_complete_path is True
            assert plan.m_ordered_ids == ("input", "gate", "eq", "comp", "output")

            rewired = [
                GraphEdge("input", "gate"),
                GraphEdge("gate", "comp"),
                GraphEdge("comp", "eq"),
                GraphEdge("eq", "output"),
            ]
            res2 = graph.m_replace_edges(rewired)
            assert res2.m_is_ok()
            plan2 = res2.m_get_data()
            assert plan2 is not None
            assert plan2.m_ordered_ids == ("input", "gate", "comp", "eq", "output")
            assert plan2.m_version > plan.m_version
        except Exception:
            raise
        finally:
            pass

    def test_cycle_and_self_loop_rejected_with_transactional_rollback(self) -> None:
        """Verify self-loops and cyclic graphs fail without mutating active plan."""
        try:
            graph = self.s_BuildGraphWithNodes(("input", "gate", "eq", "output"))
            valid_edges = [
                GraphEdge("input", "gate"),
                GraphEdge("gate", "eq"),
                GraphEdge("eq", "output"),
            ]
            assert graph.m_replace_edges(valid_edges).m_is_ok()
            before_version = graph.m_get_active_plan().m_version

            assert graph.m_replace_edges([*valid_edges, GraphEdge("gate", "gate")]).m_is_err()
            assert graph.m_get_active_plan().m_ordered_ids == (
                "input",
                "gate",
                "eq",
                "output",
            )

            cyclic = valid_edges + [GraphEdge("eq", "gate")]
            cyc_res = graph.m_replace_edges(cyclic)
            assert cyc_res.m_is_err()
            assert graph.m_get_active_plan().m_version == before_version
            assert graph.m_get_active_plan().m_ordered_ids == (
                "input",
                "gate",
                "eq",
                "output",
            )
        except Exception:
            raise
        finally:
            pass

    def test_anc_two_input_fan_in_and_mockup_edge_normalization(self) -> None:
        """Verify ANC secondary reference pin parsing and topological dependency ordering."""
        try:
            graph = self.s_BuildGraphWithNodes(
                ("input", "anc_input", "anc_filter", "gate", "output")
            )

            raw_mockup_edges = [
                {"fromNode": "node-input", "toNode": "node-anc-filter", "toPin": "pin-in-main"},
                {"fromNode": "node-anc-input", "toNode": "node-anc-filter", "toPin": "pin-in-anc"},
                {"fromNode": "node-anc-filter", "toNode": "node-gate", "toPin": "pin-in"},
                {"fromNode": "node-gate", "toNode": "node-output", "toPin": "pin-in"},
            ]
            parsed: list[GraphEdge] = []
            for raw in raw_mockup_edges:
                e_res = GraphEdgeParser.s_Parse(raw)
                assert e_res.m_is_ok()
                edge = e_res.m_get_data()
                assert edge is not None
                parsed.append(edge)

            assert parsed[1].m_source_id == "anc_input"
            assert parsed[1].m_target_id == "anc_filter"
            assert parsed[1].m_target_port == InputPortRole.ANC_REF

            res = graph.m_replace_edges(parsed)
            assert res.m_is_ok()
            plan = res.m_get_data()
            assert plan is not None
            order = plan.m_ordered_ids
            assert plan.m_has_complete_path is True
            assert order.index("input") < order.index("anc_filter")
            assert order.index("anc_input") < order.index("anc_filter")
            assert order.index("anc_filter") < order.index("gate") < order.index("output")
        except Exception:
            raise
        finally:
            pass

    def test_orphan_pruning_and_broken_path_detection(self) -> None:
        """Verify unreachable orphan nodes are excluded and broken paths flagged."""
        try:
            graph = self.s_BuildGraphWithNodes(("input", "gate", "orphan_eq", "output"))
            assert graph.m_replace_edges(
                [GraphEdge("input", "gate"), GraphEdge("gate", "output")]
            ).m_is_ok()
            plan = graph.m_get_active_plan()
            assert plan.m_has_complete_path is True
            assert "orphan_eq" not in plan.m_ordered_ids

            assert graph.m_replace_edges([GraphEdge("input", "gate")]).m_is_ok()
            broken = graph.m_get_active_plan()
            assert broken.m_has_complete_path is False
            assert broken.m_ordered_ids == ()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("wires", "message", "name"),
        [
            (
                [
                    GraphEdge("input", "gate"),
                    GraphEdge("gate", "output"),
                    GraphEdge("input", "eq"),
                    GraphEdge("eq", "output"),
                ],
                GraphConstants.MSG_INPUT_TAKEN,
                "OUTPUT",
            ),
            (
                [
                    GraphEdge("eq", "anc_filter"),
                    GraphEdge("input", "anc_filter", InputPortRole.ANC_REF),
                    GraphEdge("anc_filter", "output"),
                ],
                GraphConstants.MSG_NODE_WITHOUT_INPUT,
                "EQ",
            ),
            (
                [
                    GraphEdge("input", "eq"),
                    GraphEdge("eq", "output"),
                    GraphEdge("input", "gate"),
                    GraphEdge("gate", "output", InputPortRole.ANC_REF),
                ],
                GraphConstants.MSG_NO_REFERENCE_INPUT,
                "OUTPUT",
            ),
        ],
        ids=["two_wires_into_one_input", "node_without_input", "no_reference_input"],
    )
    def test_wires_that_are_no_chain_are_refused(
        self, wires: list[GraphEdge], message: str, name: str
    ) -> None:
        """Nodes run one after another; the refusal has the filter's display name (NEW-74)."""
        try:
            graph = self.s_BuildGraphWithNodes(("input", "gate", "eq", "anc_filter", "output"))
            before = graph.m_get_active_plan()
            refused = graph.m_replace_edges(wires)
            assert refused.m_get_code() == StatusCode.INVALID_PARAMETER
            assert refused.m_get_message() == f"{message}: '{name}'"
            assert graph.m_get_active_plan() is before and graph.m_get_edges() == []
            assert graph.m_find_wiring_problem(wires) == refused.m_get_message()
            loose = [GraphEdge("input", "output"), GraphEdge("eq", "gate")]
            assert graph.m_replace_edges(loose).m_is_ok()  # not part of the voice chain
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Refused(graph: AudioGraphService, case: str) -> ServiceResult:
        """Make the one call that the graph has to refuse in this case."""
        try:
            if case == "duplicate_node":
                return graph.m_register_node(PassthroughAudioNode(node_id="gate", name="Twin"))
            if case == "node_limit":
                for index in range(GraphConstants.MAX_NODES - len(graph.m_get_all_nodes())):
                    spare = PassthroughAudioNode(node_id=f"spare_{index}", name="Spare")
                    assert graph.m_register_node(spare).m_is_ok()
                return graph.m_register_node(PassthroughAudioNode(node_id="one_more", name="No"))
            if case == "edge_limit":
                many = [GraphEdge("input", "output")] * (GraphConstants.MAX_EDGES + 1)
                return graph.m_replace_edges(many)
            return graph.m_replace_edges([GraphEdge("input", "ghost")])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("case", "message"),
        [
            ("duplicate_node", GraphConstants.MSG_NODE_EXISTS),
            ("node_limit", GraphConstants.MSG_MAX_NODES),
            ("edge_limit", GraphConstants.MSG_MAX_EDGES),
            ("edge_to_unknown", GraphConstants.MSG_NODE_NOT_FOUND),
        ],
    )
    def test_a_refused_change_keeps_the_active_topology(self, case: str, message: str) -> None:
        """A refused node or edge change reports why; edges and processing order stay."""
        try:
            graph = self.s_BuildGraphWithNodes(("input", "gate", "output"))
            edges = [GraphEdge("input", "gate"), GraphEdge("gate", "output")]
            assert graph.m_replace_edges(edges).m_is_ok()
            result = self.c_Refused(graph, case)
            assert result.m_is_err()
            is_missing = message == GraphConstants.MSG_NODE_NOT_FOUND
            expected = StatusCode.NOT_FOUND if is_missing else StatusCode.INVALID_PARAMETER
            assert result.m_get_code() == expected
            assert message in result.m_get_message()
            assert graph.m_get_edges() == edges
            assert graph.m_get_active_plan().m_ordered_ids == ("input", "gate", "output")
        except Exception:
            raise
        finally:
            pass
