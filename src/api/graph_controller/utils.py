"""Helper utilities for GraphController payload parsing, validation, and formatting."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.controller_constants import ControllerConstants
from src.api.graph_edge_parser import GraphEdgeParser
from src.config import SettingsJsonKeys
from src.dsp_core import (
    AudioNode,
    IResponseCurveNode,
    ResponseCurve,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph import AudioGraphService, GraphEdge, GraphJsonKeys


def Api_Parse_Edge_Payload(raw_edges: object) -> ServiceResult[list[GraphEdge]]:
    """Parse raw edges list from browser canvas into validated GraphEdge objects."""
    try:
        if not isinstance(raw_edges, list):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_EDGES_LIST_REQ,
                code=StatusCode.INVALID_PARAMETER,
            )
        parsed: list[GraphEdge] = []
        for item in raw_edges:
            if not isinstance(item, dict):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_EDGE_OBJ_REQ,
                    code=StatusCode.INVALID_PARAMETER,
                )
            edge_res = GraphEdgeParser.s_Parse(item)
            edge = edge_res.m_get_data()
            if edge_res.m_is_err() or edge is None:
                return ServiceResult.s_Err(
                    edge_res.m_get_message(),
                    code=StatusCode.INVALID_PARAMETER,
                )
            parsed.append(edge)
        return ServiceResult.s_Ok(parsed)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"Failed to parse edge list: {exc}",
            code=StatusCode.INVALID_PARAMETER,
        )
    finally:
        pass


def Api_Order_Audition_Ids(
    graph: AudioGraphService,
    normalized_ids: list[str],
) -> list[str]:
    """Order multi-node audition selections according to active execution plan order."""
    try:
        if len(normalized_ids) <= 1:
            return normalized_ids
        plan = graph.m_get_active_plan()
        ordered_subset = [nid for nid in plan.m_get_ordered_ids() if nid in normalized_ids]
        remaining = [nid for nid in normalized_ids if nid not in ordered_subset]
        return ordered_subset + remaining
    except Exception:
        return normalized_ids
    finally:
        pass


def Api_Serialize_Response_Curve(curve: ResponseCurve) -> dict[str, object]:
    """Turn a response curve into the lists and keys of the JSON answer."""
    try:
        return {
            ApiResponseKeys.CURVE_FREQS_HZ: list(curve.m_freqs_hz),
            ApiResponseKeys.CURVE_TARGET_DB: list(curve.m_target_db),
            ApiResponseKeys.CURVE_RESPONSE_DB: list(curve.m_response_db),
            ApiResponseKeys.CURVE_REMOVED: [
                {ApiResponseKeys.CURVE_LOW_HZ: low, ApiResponseKeys.CURVE_HIGH_HZ: high}
                for low, high in curve.m_removed_hz
            ],
        }
    except Exception as exc:
        raise RuntimeError(f"Response curve serialization failed: {exc}") from exc
    finally:
        pass


def Api_Serialize_Node_State(node: AudioNode) -> dict[str, object]:
    """Serialize AudioNode status, mode, parameters, and telemetry dictionary."""
    try:
        state: dict[str, object] = {
            ApiResponseKeys.NODE_ID: node.m_get_node_id(),
            ApiResponseKeys.NAME: node.m_get_name(),
            SettingsJsonKeys.ENABLED: node.m_is_enabled(),
            SettingsJsonKeys.MODE: node.m_get_config_mode().value,
            GraphJsonKeys.IMPLEMENTATION_STATUS: node.m_get_implementation_status().value,
            GraphJsonKeys.IS_IMPLEMENTED: node.m_is_implemented(),
            SettingsJsonKeys.PARAMS: node.m_get_all_parameters(),
            ApiResponseKeys.TELEMETRY: node.m_get_telemetry().m_to_dict(),
        }
        if isinstance(node, IResponseCurveNode):
            curve = node.m_get_response_curve()
            data = curve.m_get_data()
            if curve.m_is_ok() and data is not None:
                state[ApiResponseKeys.RESPONSE] = Api_Serialize_Response_Curve(data)
        return state
    except Exception as exc:
        raise RuntimeError(f"Node state unavailable: {exc}") from exc
    finally:
        pass
