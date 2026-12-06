"""Unit tests for AudioGraphService, Kahn's topological sort, cycle rejection, and ANC 2-input fan-
in.
"""

from src.api.graph_edge_parser import GraphEdgeParser
from src.dsp_graph import AudioGraphService, GraphEdge, InputPortRole
from src.dsp_nodes.passthrough import PassthroughAudioNode


class TestAudioGraphService:
    """Verifies DAG compilation, rewiring, cycle rollback, orphan pruning, and DOM ID parsing."""

    @staticmethod
    def _build_graph_with_nodes(ids: tuple[str, ...]) -> AudioGraphService:
        graph = AudioGraphService()
        for nid in ids:
            assert graph.m_register_node(
                PassthroughAudioNode(node_id=nid, name=nid.upper())
            ).m_is_ok()
        return graph

    def test_linear_chain_and_dynamic_rewire(self) -> None:
        graph = self._build_graph_with_nodes(("input", "gate", "eq", "comp", "output"))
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
        assert plan.m_has_complete_path() is True
        assert plan.m_get_ordered_ids() == ("input", "gate", "eq", "comp", "output")

        # Rewire to put comp before eq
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
        assert plan2.m_get_ordered_ids() == ("input", "gate", "comp", "eq", "output")
        assert plan2.m_get_version() > plan.m_get_version()

    def test_cycle_and_self_loop_rejected_with_transactional_rollback(self) -> None:
        graph = self._build_graph_with_nodes(("input", "gate", "eq", "output"))
        valid_edges = [
            GraphEdge("input", "gate"),
            GraphEdge("gate", "eq"),
            GraphEdge("eq", "output"),
        ]
        assert graph.m_replace_edges(valid_edges).m_is_ok()
        before_version = graph.m_get_active_plan().m_get_version()

        # Self-loop rejected
        assert graph.m_add_edge(GraphEdge("gate", "gate")).m_is_err()
        assert graph.m_get_active_plan().m_get_ordered_ids() == ("input", "gate", "eq", "output")

        # Feedback cycle eq -> gate rejected; previous plan stays untouched
        cyclic = valid_edges + [GraphEdge("eq", "gate")]
        cyc_res = graph.m_replace_edges(cyclic)
        assert cyc_res.m_is_err()
        assert graph.m_get_active_plan().m_get_version() == before_version
        assert graph.m_get_active_plan().m_get_ordered_ids() == ("input", "gate", "eq", "output")

    def test_anc_two_input_fan_in_and_mockup_edge_normalization(self) -> None:
        graph = self._build_graph_with_nodes(("input", "anc_input", "anc_filter", "gate", "output"))

        raw_mockup_edges = [
            {"fromNode": "node-input", "toNode": "node-anc-filter", "toPin": "pin-in-main"},
            {"fromNode": "node-anc-input", "toNode": "node-anc-filter", "toPin": "pin-in-anc"},
            {"fromNode": "node-anc-filter", "toNode": "node-gate", "toPin": "pin-in"},
            {"fromNode": "node-gate", "toNode": "node-output", "toPin": "pin-in"},
        ]
        parsed: list[GraphEdge] = []
        for raw in raw_mockup_edges:
            e_res = GraphEdgeParser.parse(raw)
            assert e_res.m_is_ok()
            edge = e_res.m_get_data()
            assert edge is not None
            parsed.append(edge)

        assert parsed[1].m_get_source_id() == "anc_input"
        assert parsed[1].m_get_target_id() == "anc_filter"
        assert parsed[1].m_get_target_port() == InputPortRole.ANC_REF

        res = graph.m_replace_edges(parsed)
        assert res.m_is_ok()
        plan = res.m_get_data()
        assert plan is not None
        order = plan.m_get_ordered_ids()
        assert plan.m_has_complete_path() is True
        assert order.index("input") < order.index("anc_filter")
        assert order.index("anc_input") < order.index("anc_filter")
        assert order.index("anc_filter") < order.index("gate") < order.index("output")

    def test_orphan_pruning_and_broken_path_detection(self) -> None:
        graph = self._build_graph_with_nodes(("input", "gate", "orphan_eq", "output"))
        assert graph.m_replace_edges(
            [GraphEdge("input", "gate"), GraphEdge("gate", "output")]
        ).m_is_ok()
        plan = graph.m_get_active_plan()
        assert plan.m_has_complete_path() is True
        assert plan.m_is_reachable("orphan_eq") is False
        assert "orphan_eq" not in plan.m_get_ordered_ids()

        # Break input -> output path
        assert graph.m_replace_edges([GraphEdge("input", "gate")]).m_is_ok()
        broken = graph.m_get_active_plan()
        assert broken.m_has_complete_path() is False
        assert broken.m_get_ordered_ids() == ()
