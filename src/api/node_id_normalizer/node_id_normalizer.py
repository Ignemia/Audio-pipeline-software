"""DOM-to-canonical node ID normalization helper."""

from src.api.graph_edge_parser_constants import GraphEdgeParserConstants


class NodeIdNormalizer:
    """Converts mockup DOM ids (e.g. 'node-anc-input') to canonical node ids ('anc_input')."""

    @staticmethod
    def s_Normalize(raw_id: str) -> str:
        """Strip the DOM prefix and replace dashes with underscores."""
        try:
            cleaned = raw_id.strip()
            prefix = GraphEdgeParserConstants.NODE_DOM_PREFIX
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix) :]
            return cleaned.replace(
                GraphEdgeParserConstants.DOM_SEPARATOR,
                GraphEdgeParserConstants.ID_SEPARATOR,
            )
        except Exception:
            return raw_id
        finally:
            pass
