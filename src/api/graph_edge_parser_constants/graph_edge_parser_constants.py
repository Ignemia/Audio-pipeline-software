"""Mockup-specific payload keys and DOM naming conventions."""


class GraphEdgeParserConstants:
    """Mockup-specific payload keys and DOM naming conventions."""

    FROM_NODE: str = "fromNode"
    TO_NODE: str = "toNode"
    TO_PIN: str = "toPin"
    PIN_ANC: str = "pin-in-anc"
    NODE_DOM_PREFIX: str = "node-"
    DOM_SEPARATOR: str = "-"
    ID_SEPARATOR: str = "_"
    MSG_SOURCE_PORT: str = "Unknown source_port"
    MSG_EDGE_IDS: str = "Edge requires non-empty source and target node IDs"
