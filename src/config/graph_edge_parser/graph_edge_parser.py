"""REST edge payload parser (API keys or keys of the page) into typed GraphEdge objects."""

from src.common import NodeIdNormalizer
from src.config.graph_edge_parser_constants import GraphEdgeParserConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import GraphEdge, GraphJsonKeys, InputPortRole


class GraphEdgeParser:
    """Parses canonical API keys or the graphEdges keys of the page into a GraphEdge."""

    @staticmethod
    def s_Parse(data: dict) -> ServiceResult[GraphEdge]:
        """Return ServiceResult[GraphEdge]; empty endpoints and unknown ports are rejected."""
        try:
            raw_src = data.get(GraphJsonKeys.SOURCE_ID) or data.get(
                GraphEdgeParserConstants.FROM_NODE
            )
            raw_dst = data.get(GraphJsonKeys.TARGET_ID) or data.get(
                GraphEdgeParserConstants.TO_NODE
            )
            if (
                not isinstance(raw_src, str)
                or not isinstance(raw_dst, str)
                or not raw_src
                or not raw_dst
            ):
                return ServiceResult.s_Err(
                    GraphEdgeParserConstants.MSG_EDGE_IDS,
                    code=StatusCode.INVALID_PARAMETER,
                )

            ports = [role.value for role in InputPortRole]
            raw_port = data.get(GraphJsonKeys.TARGET_PORT)
            if raw_port is not None and str(raw_port).lower() not in ports:
                return ServiceResult.s_Err(
                    GraphEdgeParserConstants.MSG_EDGE_PORT.format(ports=", ".join(ports)),
                    code=StatusCode.INVALID_PARAMETER,
                )
            raw_pin = str(data.get(GraphEdgeParserConstants.TO_PIN, "")).lower()
            port = (
                InputPortRole.ANC_REF
                if str(raw_port).lower() == InputPortRole.ANC_REF.value
                or raw_pin == GraphEdgeParserConstants.PIN_ANC
                else InputPortRole.MAIN
            )
            return ServiceResult.s_Ok(
                GraphEdge(
                    m_source_id=NodeIdNormalizer.s_Normalize(raw_src),
                    m_target_id=NodeIdNormalizer.s_Normalize(raw_dst),
                    m_target_port=port,
                )
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, code=StatusCode.INVALID_PARAMETER
            )
        finally:
            pass
