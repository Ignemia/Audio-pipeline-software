"""Helper of GraphController: the wires of a payload."""

from src.api.controller_constants import ControllerConstants
from src.config.graph_edge_parser import GraphEdgeParser
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import GraphEdge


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
        return LoggedFailure.s_Unexpected(
            exc, RuntimeEventCategory.GRAPH, code=StatusCode.INVALID_PARAMETER
        )
    finally:
        pass
