"""REST edge payload parser (API keys or keys of the page) into typed GraphEdge objects."""

from src.api.graph_edge_parser_constants import GraphEdgeParserConstants
from src.common import NodeIdNormalizer
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import GraphEdge, GraphJsonKeys, InputPortRole


class GraphEdgeParser:
    """Parses canonical API keys or the graphEdges keys of the page into a GraphEdge."""

    @staticmethod
    def s_Parse(data: dict) -> ServiceResult[GraphEdge]:
        """Return ServiceResult[GraphEdge]; empty or non-string endpoints are rejected."""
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

            raw_port = str(data.get(GraphJsonKeys.TARGET_PORT, "")).lower()
            raw_pin = str(data.get(GraphEdgeParserConstants.TO_PIN, "")).lower()
            port = (
                InputPortRole.ANC_REF
                if raw_port == InputPortRole.ANC_REF.value
                or raw_pin == GraphEdgeParserConstants.PIN_ANC
                else InputPortRole.MAIN
            )
            return ServiceResult.s_Ok(
                GraphEdge(
                    source_id=NodeIdNormalizer.s_Normalize(raw_src),
                    target_id=NodeIdNormalizer.s_Normalize(raw_dst),
                    target_port=port,
                )
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed to parse edge payload: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass
