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
        (
            "place list",
            {"layout": {"node_positions": [1]}},
            SettingsSchemaConstants.MSG_INVALID_POSITION_MAP,
        ),
        (
            "node switch as text",
            {"nodes": {"gate": {"enabled": "false"}}},
            SettingsSchemaConstants.MSG_INVALID_NODE_KEY.format(key="enabled", node="gate"),
        ),
        (
            "bypass as number",
            {"nodes": {"gate": {"bypassed": 1}}},
            SettingsSchemaConstants.MSG_INVALID_NODE_KEY.format(key="bypassed", node="gate"),
        ),
        (
            "unknown node mode",
            {"nodes": {"gate": {"mode": "expert"}}},
            SettingsSchemaConstants.MSG_INVALID_NODE_KEY.format(key="mode", node="gate"),
        ),
        (
            "parameter list",
            {"nodes": {"gate": {"params": []}}},
            SettingsSchemaConstants.MSG_INVALID_NODE_KEY.format(key="params", node="gate"),
        ),
        (
            "preset number",
            {"nodes": {"gate": {"active_preset": 4}}},
            SettingsSchemaConstants.MSG_INVALID_NODE_KEY.format(key="active_preset", node="gate"),
        ),
        (
            "input device name",
            {"global": {"input_device_name": 5}},
            SettingsSchemaConstants.MSG_GLOBAL_FIELD_REJECTED.format(
                key="input_device_name",
                reason=SettingsSchemaConstants.MSG_INVALID_KEY.format(key="input_device_name"),
            ),
        ),
        (
            "input device host api",
            {"global": {"input_device_host_api": 5}},
            SettingsSchemaConstants.MSG_GLOBAL_FIELD_REJECTED.format(
                key="input_device_host_api",
                reason=SettingsSchemaConstants.MSG_INVALID_KEY.format(key="input_device_host_api"),
            ),
        ),
        (
            "monitor device name",
            {"global": {"monitor_device_name": 5}},
            SettingsSchemaConstants.MSG_GLOBAL_FIELD_REJECTED.format(
                key="monitor_device_name",
                reason=SettingsSchemaConstants.MSG_INVALID_KEY.format(key="monitor_device_name"),
            ),
        ),
    ]
