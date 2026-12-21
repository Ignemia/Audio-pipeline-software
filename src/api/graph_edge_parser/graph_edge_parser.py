"""REST/mockup edge payload parser into typed GraphEdge objects."""

from src.api.graph_edge_parser_constants import GraphEdgeParserConstants
from src.api.node_id_normalizer import NodeIdNormalizer
from src.dsp_core import OutputPortRole, ServiceResult, StatusCode
from src.dsp_graph import GraphEdge, GraphJsonKeys, InputPortRole


class GraphEdgeParser:
    """Parses canonical API keys or mockup graphEdges keys into a GraphEdge."""

    @staticmethod
    def s_Parse(data: dict) -> ServiceResult[GraphEdge]:
        """Return ServiceResult[GraphEdge]; bad endpoints or an unknown source port are rejected.

        An edge without source_port (every file saved before 2026-12-21) means MAIN.
        """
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
            raw_source_port = data.get(GraphJsonKeys.SOURCE_PORT, OutputPortRole.MAIN.value)
            source_port = OutputPortRole.try_from_str(raw_source_port)
            if source_port is None:
                return ServiceResult.s_Err(
                    f"{GraphEdgeParserConstants.MSG_SOURCE_PORT}: '{raw_source_port}'",
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.s_Ok(
                GraphEdge(
                    source_id=NodeIdNormalizer.s_Normalize(raw_src),
                    target_id=NodeIdNormalizer.s_Normalize(raw_dst),
                    target_port=port,
                    source_port=source_port,
                )
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed to parse edge payload: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass
