"""Parsing helpers for UserSettingsDocument sections."""

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.ui_window_settings import UiWindowSettings
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AuditionSelection, GraphConstants, GraphEdge


def Config_Normalize_Active_Nodes(raw_active: list[object]) -> list[str]:
    """Normalize active node IDs and guarantee mandatory input/output endpoints."""
    try:
        from src.api import NodeIdNormalizer

        cleaned = [
            NodeIdNormalizer.s_Normalize(item)
            for item in raw_active
            if isinstance(item, str) and item.strip()
        ]
        for required_id in (GraphConstants.INPUT_NODE_ID, GraphConstants.OUTPUT_NODE_ID):
            if required_id not in cleaned:
                cleaned.append(required_id)
        return list(dict.fromkeys(cleaned))
    except Exception as exc:
        raise RuntimeError("Failed to normalize the active nodes") from exc
    finally:
        pass


def Config_Parse_Nodes_Section(
    raw: dict[str, object],
    merged_nodes: dict[str, NodeSettingsModel],
    strict: bool,
) -> ServiceResult[dict[str, NodeSettingsModel]]:
    """Parse nodes settings section into node_id -> NodeSettingsModel mapping."""
    try:
        from src.api import NodeIdNormalizer

        if SettingsJsonKeys.NODES not in raw:
            return ServiceResult.s_Ok(merged_nodes)
        raw_nodes = raw[SettingsJsonKeys.NODES]
        if not isinstance(raw_nodes, dict):
            if strict:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_NODES_SECTION,
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.s_Ok(merged_nodes)
        for raw_id, node_payload in raw_nodes.items():
            nid = NodeIdNormalizer.s_Normalize(str(raw_id))
            base_node = merged_nodes.get(nid)
            node_res = NodeSettingsModel.s_FromDict(nid, node_payload, base=base_node)
            parsed_node = node_res.m_get_data()
            if node_res.m_is_err() or parsed_node is None:
                if strict:
                    return ServiceResult.s_Err(
                        node_res.m_get_message(),
                        code=StatusCode.INVALID_PARAMETER,
                    )
                continue
            merged_nodes[nid] = parsed_node
        return ServiceResult.s_Ok(merged_nodes)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"{SettingsSchemaConstants.MSG_INVALID_NODES_SECTION}: {exc}",
            code=StatusCode.INVALID_PARAMETER,
        )
    finally:
        pass


def Config_Parse_Edges_List(
    raw_edges: object,
    default_edges: list[GraphEdge],
    strict: bool,
) -> ServiceResult[list[GraphEdge]]:
    """Parse list of raw edge dictionaries strictly or leniently."""
    try:
        if not isinstance(raw_edges, list):
            if strict:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_EDGES_LIST,
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.s_Ok(default_edges)
        from src.api import GraphEdgeParser

        parsed_edges: list[GraphEdge] = []
        for item in raw_edges:
            edge_res = GraphEdgeParser.s_Parse(item) if isinstance(item, dict) else None
            edge_obj = edge_res.m_get_data() if edge_res is not None else None
            if edge_res is None or edge_res.m_is_err() or edge_obj is None:
                if strict:
                    err_msg = (
                        edge_res.m_get_message()
                        if edge_res is not None
                        else SettingsSchemaConstants.MSG_INVALID_EDGES_LIST
                    )
                    return ServiceResult.s_Err(err_msg, code=StatusCode.INVALID_PARAMETER)
                return ServiceResult.s_Ok(default_edges)
            parsed_edges.append(edge_obj)
        return ServiceResult.s_Ok(parsed_edges)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"{SettingsSchemaConstants.MSG_INVALID_EDGES_LIST}: {exc}",
            code=StatusCode.INVALID_PARAMETER,
        )
    finally:
        pass


def Config_Parse_Audition_Section(
    raw_aud: object,
    default_aud: AuditionSelection,
    strict: bool,
) -> ServiceResult[AuditionSelection]:
    """Parse graph.audition dictionary into AuditionSelection."""
    try:
        if not isinstance(raw_aud, dict):
            if strict:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION,
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.s_Ok(default_aud)
        raw_mode = raw_aud.get(SettingsJsonKeys.MODE)
        parsed_mode = AuditionSelection.s_TryParseMode(raw_mode) if raw_mode is not None else None
        if raw_mode is not None and parsed_mode is None and strict:
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION,
                code=StatusCode.INVALID_PARAMETER,
            )
        sel_ids = raw_aud.get(SettingsJsonKeys.SELECTED_NODE_IDS)
        if isinstance(sel_ids, list):
            from src.api import NodeIdNormalizer

            norm_ids = [
                NodeIdNormalizer.s_Normalize(str(nid)) for nid in sel_ids if str(nid).strip()
            ]
            return ServiceResult.s_Ok(
                AuditionSelection.s_FromNodeIds(norm_ids, explicit_mode=parsed_mode)
            )
        if strict:
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION,
                code=StatusCode.INVALID_PARAMETER,
            )
        return ServiceResult.s_Ok(default_aud)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"{SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION}: {exc}",
            code=StatusCode.INVALID_PARAMETER,
        )
    finally:
        pass


def Config_Parse_Graph_Section(
    raw: dict[str, object],
    active_nodes: list[str],
    edges: list[GraphEdge],
    audition: AuditionSelection,
    strict: bool,
) -> ServiceResult[tuple[list[str], list[GraphEdge], AuditionSelection]]:
    """Parse active_nodes, edges, and audition fields from the graph section."""
    try:
        if SettingsJsonKeys.GRAPH not in raw:
            return ServiceResult.s_Ok((active_nodes, edges, audition))
        raw_graph = raw[SettingsJsonKeys.GRAPH]
        if not isinstance(raw_graph, dict):
            if strict:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_GRAPH_SECTION,
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.s_Ok((active_nodes, edges, audition))

        if SettingsJsonKeys.ACTIVE_NODES in raw_graph:
            raw_active = raw_graph[SettingsJsonKeys.ACTIVE_NODES]
            if not isinstance(raw_active, list):
                if strict:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_ACTIVE_NODES,
                        code=StatusCode.INVALID_PARAMETER,
                    )
            else:
                active_nodes = Config_Normalize_Active_Nodes(raw_active)

        if SettingsJsonKeys.EDGES in raw_graph:
            edges_result = Config_Parse_Edges_List(
                raw_graph[SettingsJsonKeys.EDGES], edges, strict
            )
            parsed_edges = edges_result.m_get_data()
            if edges_result.m_is_err() or parsed_edges is None:
                return ServiceResult.s_Err(
                    edges_result.m_get_message(), code=StatusCode.INVALID_PARAMETER
                )
            edges = parsed_edges

        if SettingsJsonKeys.AUDITION in raw_graph:
            audition_result = Config_Parse_Audition_Section(
                raw_graph[SettingsJsonKeys.AUDITION], audition, strict
            )
            parsed_audition = audition_result.m_get_data()
            if audition_result.m_is_err() or parsed_audition is None:
                return ServiceResult.s_Err(
                    audition_result.m_get_message(), code=StatusCode.INVALID_PARAMETER
                )
            audition = parsed_audition

        return ServiceResult.s_Ok((active_nodes, edges, audition))
    except Exception as exc:
        return ServiceResult.s_Err(
            f"{SettingsSchemaConstants.MSG_INVALID_GRAPH_SECTION}: {exc}",
            code=StatusCode.INVALID_PARAMETER,
        )
    finally:
        pass


def Config_Parse_Layout_And_Ui(
    raw: dict[str, object],
    merged_positions: dict[str, NodePosition2D],
    ui_cfg: UiWindowSettings,
    strict: bool,
) -> ServiceResult[tuple[dict[str, NodePosition2D], UiWindowSettings]]:
    """Parse layout node_positions and UI window dimensions."""
    try:
        if SettingsJsonKeys.LAYOUT in raw:
            raw_layout = raw[SettingsJsonKeys.LAYOUT]
            if not isinstance(raw_layout, dict):
                if strict:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_LAYOUT_SECTION,
                        code=StatusCode.INVALID_PARAMETER,
                    )
            else:
                raw_pos_map = raw_layout.get(SettingsJsonKeys.NODE_POSITIONS)
                if isinstance(raw_pos_map, dict):
                    for raw_key, pos_val in raw_pos_map.items():
                        dom_key = DefaultSettingsFactory.s_ToDomNodeId(str(raw_key))
                        pos_res = NodePosition2D.s_FromDict(pos_val)
                        pos_obj = pos_res.m_get_data()
                        if pos_res.m_is_err() or pos_obj is None:
                            if strict:
                                return ServiceResult.s_Err(
                                    pos_res.m_get_message(),
                                    code=StatusCode.INVALID_PARAMETER,
                                )
                            continue
                        merged_positions[dom_key] = pos_obj

        if SettingsJsonKeys.UI in raw:
            ui_res = UiWindowSettings.s_FromDict(raw[SettingsJsonKeys.UI])
            ui_obj = ui_res.m_get_data()
            if ui_res.m_is_err() or ui_obj is None:
                if strict:
                    return ServiceResult.s_Err(
                        ui_res.m_get_message(),
                        code=StatusCode.INVALID_PARAMETER,
                    )
            else:
                ui_cfg = ui_obj

        return ServiceResult.s_Ok((merged_positions, ui_cfg))
    except Exception as exc:
        return ServiceResult.s_Err(
            f"{SettingsSchemaConstants.MSG_INVALID_LAYOUT_SECTION}: {exc}",
            code=StatusCode.INVALID_PARAMETER,
        )
    finally:
        pass
