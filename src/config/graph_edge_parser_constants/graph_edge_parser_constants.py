"""Payload keys of the page and DOM naming conventions."""


class GraphEdgeParserConstants:
    """Payload keys of the page and DOM naming conventions."""

    FROM_NODE: str = "fromNode"
    TO_NODE: str = "toNode"
    TO_PIN: str = "toPin"
    PIN_ANC: str = "pin-in-anc"
    MSG_EDGE_IDS: str = "A wire needs a filter at both ends"
    MSG_EDGE_PORT: str = "Edge target_port must be one of: {ports}"
