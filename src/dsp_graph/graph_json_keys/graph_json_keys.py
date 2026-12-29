"""Canonical dictionary keys for graph edge and topology serialization."""


class GraphJsonKeys:
    """JSON field constants for graph topology serialization."""

    SOURCE_ID: str = "source_id"
    TARGET_ID: str = "target_id"
    TARGET_PORT: str = "target_port"
    NODES: str = "nodes"
    EDGES: str = "edges"
    ORDERED_IDS: str = "ordered_ids"
    VERSION: str = "version"
    IMPLEMENTATION_STATUS: str = "implementation_status"
    IS_IMPLEMENTED: str = "is_implemented"
    NODE_ID: str = "node_id"
    NAME: str = "name"
    ENABLED: str = "enabled"
    MODE: str = "mode"
    PARAMS: str = "params"

