"""Translation of mockup/REST edge payloads and DOM node ids into typed GraphEdge objects."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import GraphEdge, GraphJsonKeys, InputPortRole


class GraphEdgeParserConstants:
    """Mockup-specific payload keys and DOM naming conventions."""

    FROM_NODE: str = "fromNode"
    TO_NODE: str = "toNode"
    TO_PIN: str = "toPin"
    PIN_ANC: str = "pin-in-anc"
    NODE_DOM_PREFIX: str = "node-"
    DOM_SEPARATOR: str = "-"
    ID_SEPARATOR: str = "_"
    MSG_EDGE_IDS: str = "Edge requires non-empty source and target node IDs"


class NodeIdNormalizer:
    """Converts mockup DOM ids (e.g. 'node-anc-input') to canonical node ids ('anc_input')."""

    @classmethod
    def normalize(cls, raw_id: str) -> str:
        """Strip the DOM prefix and replace dashes with underscores."""
        cleaned = raw_id.strip()
        prefix = GraphEdgeParserConstants.NODE_DOM_PREFIX
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :]
        return cleaned.replace(
            GraphEdgeParserConstants.DOM_SEPARATOR, GraphEdgeParserConstants.ID_SEPARATOR
        )


class GraphEdgeParser:
    """Parses canonical API keys or mockup graphEdges keys into a GraphEdge."""

    @classmethod
    def parse(cls, data: dict) -> ServiceResult[GraphEdge]:
        """Return ServiceResult[GraphEdge]; empty or non-string endpoints are rejected."""
        raw_src = data.get(GraphJsonKeys.SOURCE_ID) or data.get(GraphEdgeParserConstants.FROM_NODE)
        raw_dst = data.get(GraphJsonKeys.TARGET_ID) or data.get(GraphEdgeParserConstants.TO_NODE)
        if (
            not isinstance(raw_src, str)
            or not isinstance(raw_dst, str)
            or not raw_src
            or not raw_dst
        ):
            return ServiceResult.s_Err(
                GraphEdgeParserConstants.MSG_EDGE_IDS, code=StatusCode.INVALID_PARAMETER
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
                source_id=NodeIdNormalizer.normalize(raw_src),
                target_id=NodeIdNormalizer.normalize(raw_dst),
                target_port=port,
            )
        )
