"""Broken sections of a whole settings document that a strict replacement must refuse."""

from typing import ClassVar

from src.api import GraphEdgeParserConstants
from src.config import SettingsSchemaConstants


class StrictRefusalCases:
    """Each case: name, the broken top-level section and the refusal message."""

    CASES: ClassVar[list[tuple[str, dict[str, object], str]]] = [
        (
            "nodes section",
            {"nodes": []},
            SettingsSchemaConstants.MSG_INVALID_NODES_SECTION,
        ),
        (
            "node entry",
            {"nodes": {"gate": 5}},
            SettingsSchemaConstants.MSG_INVALID_NODE_ENTRY,
        ),
        (
            "graph section",
            {"graph": 3},
            SettingsSchemaConstants.MSG_INVALID_GRAPH_SECTION,
        ),
        (
            "active node list",
            {"graph": {"active_nodes": "gate"}},
            SettingsSchemaConstants.MSG_INVALID_ACTIVE_NODES,
        ),
        (
            "edge list",
            {"graph": {"edges": {}}},
            SettingsSchemaConstants.MSG_INVALID_EDGES_LIST,
        ),
        (
            "edge shape",
            {"graph": {"edges": ["gate"]}},
            SettingsSchemaConstants.MSG_INVALID_EDGES_LIST,
        ),
        (
            "edge without ends",
            {"graph": {"edges": [{}]}},
            GraphEdgeParserConstants.MSG_EDGE_IDS,
        ),
        (
            "audition section",
            {"graph": {"audition": 3}},
            SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION,
        ),
        (
            "audition mode",
            {"graph": {"audition": {"mode": "loud", "selected_node_ids": []}}},
            SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION,
        ),
        (
            "audition without nodes",
            {"graph": {"audition": {}}},
            SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION,
        ),
        (
            "layout section",
            {"layout": []},
            SettingsSchemaConstants.MSG_INVALID_LAYOUT_SECTION,
        ),
        (
            "position entry",
            {"layout": {"node_positions": {"node-gate": 4}}},
            SettingsSchemaConstants.MSG_INVALID_POSITION_ENTRY,
        ),
        (
            "position without y",
            {"layout": {"node_positions": {"node-gate": {"x": 5}}}},
            SettingsSchemaConstants.MSG_INVALID_POSITION_COORDS,
        ),
    ]
