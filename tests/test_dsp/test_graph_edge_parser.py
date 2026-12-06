"""GraphEdgeParser and NodeIdNormalizer (refactor stage S3.4)."""

from src.api import GraphEdgeParser, NodeIdNormalizer
from src.dsp_core import StatusCode
from src.dsp_graph import InputPortRole


class TestNodeIdNormalizer:
    """DOM id handling."""

    def test_prefix_dash_and_whitespace(self) -> None:
        assert NodeIdNormalizer.s_Normalize("node-anc-input") == "anc_input"
        assert NodeIdNormalizer.s_Normalize("  node-gate ") == "gate"
        assert NodeIdNormalizer.s_Normalize("hpf") == "hpf"


class TestGraphEdgeParser:
    """Canonical and mockup payload shapes."""

    def test_canonical_keys(self) -> None:
        res = GraphEdgeParser.s_Parse(
            {"source_id": "input", "target_id": "aec", "target_port": "main"}
        )
        edge = res.m_get_data()
        assert res.m_is_ok() and edge is not None
        assert edge.m_get_source_id() == "input" and edge.m_get_target_id() == "aec"
        assert edge.m_get_target_port() == InputPortRole.MAIN

    def test_mockup_keys_and_anc_pin(self) -> None:
        res = GraphEdgeParser.s_Parse(
            {"fromNode": "node-anc-input", "toNode": "node-anc-filter", "toPin": "pin-in-anc"}
        )
        edge = res.m_get_data()
        assert edge is not None
        assert edge.m_get_source_id() == "anc_input" and edge.m_get_target_id() == "anc_filter"
        assert edge.m_get_target_port() == InputPortRole.ANC_REF

    def test_missing_or_non_string_ids_rejected(self) -> None:
        for payload in (
            {},
            {"source_id": "a"},
            {"source_id": 1, "target_id": "b"},
            {"fromNode": "", "toNode": "x"},
        ):
            res = GraphEdgeParser.s_Parse(payload)
            assert res.m_is_err() and res.m_get_code() == StatusCode.INVALID_PARAMETER
