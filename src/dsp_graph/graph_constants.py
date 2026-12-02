"""Graph constants."""



from src.dsp_core import (
    NodeIds,
)


class GraphConstants:
    """Topology identifiers, limits, and diagnostic strings."""

    INPUT_NODE_ID: str = NodeIds.INPUT
    OUTPUT_NODE_ID: str = NodeIds.OUTPUT
    MAX_NODES: int = 64
    MAX_EDGES: int = 128
    MSG_NODE_REGISTERED: str = "Node registered in audio graph"
    MSG_NODE_REMOVED: str = "Node removed from audio graph"
    MSG_NODE_EXISTS: str = "Node ID already exists in audio graph"
    MSG_NODE_NOT_FOUND: str = "Node ID not found in audio graph"
    MSG_MAX_NODES: str = "Maximum graph node capacity reached"
    MSG_MAX_EDGES: str = "Maximum graph edge capacity reached"
    MSG_SELF_LOOP: str = "Self-loop edge is forbidden in DAG"
    MSG_CYCLE_DETECTED: str = "Feedback cycle rejected; previous valid topology preserved"
    MSG_PLAN_COMPILED: str = "Audio DAG compiled cleanly"


class GraphJsonKeys:
    """Canonical dictionary keys for graph edge and topology serialization."""

    SOURCE_ID: str = "source_id"
    TARGET_ID: str = "target_id"
    TARGET_PORT: str = "target_port"
    NODES: str = "nodes"
    EDGES: str = "edges"
    ORDERED_IDS: str = "ordered_ids"
    VERSION: str = "version"
    IMPLEMENTATION_STATUS: str = "implementation_status"
    IS_IMPLEMENTED: str = "is_implemented"
