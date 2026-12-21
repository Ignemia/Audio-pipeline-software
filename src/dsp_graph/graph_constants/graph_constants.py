"""Graph constants."""

from src.dsp_core import NodeIds


class GraphConstants:
    """Topology identifiers, limits, and diagnostic strings."""

    INPUT_NODE_ID: str = NodeIds.INPUT
    OUTPUT_NODE_ID: str = NodeIds.OUTPUT
    MAX_NODES: int = 64
    MAX_EDGES: int = 128
    MAX_ALIGN_MS: float = 5000.0  # longest branch difference that can be aligned
    MS_PER_S: float = 1000.0
    MSG_NODE_REGISTERED: str = "Node registered in audio graph"
    MSG_NODE_REMOVED: str = "Node removed from audio graph"
    MSG_NODE_EXISTS: str = "Node ID already exists in audio graph"
    MSG_NODE_NOT_FOUND: str = "Node ID not found in audio graph"
    MSG_MAX_NODES: str = "Maximum graph node capacity reached"
    MSG_MAX_EDGES: str = "Maximum graph edge capacity reached"
    MSG_PORT_NOT_FOUND: str = "Node does not have this output port"
    MSG_SELF_LOOP: str = "Self-loop edge is forbidden in DAG"
    MSG_CYCLE_DETECTED: str = "Feedback cycle rejected; previous valid topology preserved"
    MSG_PLAN_COMPILED: str = "Audio DAG compiled cleanly"
    MSG_VOICE_MODELS_LOADED: str = "Detector model loaded"
    MSG_VOICE_MODELS_UNUSED: str = (
        "Model downloaded; no speech gate uses it yet (choose it as Detector Backend)"
    )
    MSG_VOICE_MODELS_FALLBACK: str = (
        "The model file is installed, but the speech gate still runs a fallback detector "
        "(is onnxruntime installed?)"
    )

