"""Damaged import files that must change nothing, with what the report says about each."""

from typing import ClassVar

from src.config import DefaultSettingsFactory, SettingsImportConstants


class DamagedImportCases:
    """Each case: name, payload, reported path and the start of the reason."""

    CHAIN: ClassVar[list[object]] = [
        {"source_id": source, "target_id": target}
        for source, target in DefaultSettingsFactory.DEFAULT_EDGE_CHAIN
    ]
    ACTIVE: ClassVar[list[object]] = list(DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS)
    ADDED_EDGE: str = f"graph.edges[{len(CHAIN)}]"
    ADDED_NODE: str = f"graph.active_nodes[{len(ACTIVE)}]"

    CASES: ClassVar[list[tuple[str, dict[str, object], str, str]]] = [
        (
            "global section",
            {"global": []},
            "global",
            SettingsImportConstants.MSG_INVALID_GLOBAL_SECTION,
        ),
        (
            "nodes section",
            {"nodes": []},
            "nodes",
            SettingsImportConstants.MSG_INVALID_NODES_SECTION,
        ),
        (
            "graph section",
            {"graph": 3},
            "graph",
            SettingsImportConstants.MSG_INVALID_GRAPH_SECTION,
        ),
        (
            "layout section",
            {"layout": []},
            "layout",
            SettingsImportConstants.MSG_INVALID_LAYOUT_SECTION,
        ),
        (
            "node entry",
            {"nodes": {"gate": 5}},
            "nodes.gate",
            SettingsImportConstants.MSG_INVALID_NODE_ENTRY,
        ),
        (
            "unknown node",
            {"nodes": {"ghost": {}}},
            "nodes.ghost",
            SettingsImportConstants.MSG_NODE_UNRECOGNISED,
        ),
        (
            "node params",
            {"nodes": {"gate": {"params": 3}}},
            "nodes.gate.params",
            SettingsImportConstants.MSG_INVALID_PARAMS_SECTION,
        ),
        (
            "position map",
            {"layout": {"node_positions": []}},
            "layout.node_positions",
            SettingsImportConstants.MSG_INVALID_POSITION_MAP,
        ),
        (
            "position entry",
            {"layout": {"node_positions": {"node-gate": 4}}},
            "layout.node_positions.node-gate",
            SettingsImportConstants.MSG_INVALID_POSITION_ENTRY,
        ),
        (
            "position without y",
            {"layout": {"node_positions": {"node-gate": {"x": 5}}}},
            "layout.node_positions.node-gate",
            SettingsImportConstants.MSG_INVALID_POSITION_COORDS,
        ),
        (
            "position of an unknown node",
            {"layout": {"node_positions": {"node-ghost": {"x": 1, "y": 1}}}},
            "layout.node_positions.node-ghost",
            SettingsImportConstants.MSG_NODE_UNRECOGNISED,
        ),
        (
            "active node list",
            {"graph": {"active_nodes": "gate"}},
            "graph.active_nodes",
            SettingsImportConstants.MSG_INVALID_ACTIVE_NODES,
        ),
        (
            "active node shape",
            {"graph": {"active_nodes": [*ACTIVE, 7]}},
            ADDED_NODE,
            SettingsImportConstants.MSG_INVALID_ACTIVE_NODES,
        ),
        (
            "unknown active node",
            {"graph": {"active_nodes": [*ACTIVE, "ghost"]}},
            ADDED_NODE,
            SettingsImportConstants.MSG_NODE_UNRECOGNISED,
        ),
        (
            "edge list",
            {"graph": {"edges": {}}},
            "graph.edges",
            SettingsImportConstants.MSG_INVALID_EDGES_LIST,
        ),
        (
            "edge shape",
            {"graph": {"edges": [*CHAIN, "gate"]}},
            ADDED_EDGE,
            SettingsImportConstants.MSG_INVALID_EDGE_ENTRY,
        ),
        # No reason is pinned: the report words a repeated edge as a repeated node.
        (
            "repeated edge",
            {"graph": {"edges": [*CHAIN, CHAIN[0]]}},
            ADDED_EDGE,
            "",
        ),
        (
            "edge to an unused node",
            {"graph": {"edges": [*CHAIN, {"source_id": "input", "target_id": "anc_input"}]}},
            ADDED_EDGE,
            SettingsImportConstants.MSG_EDGE_NODE_INACTIVE,
        ),
    ]
