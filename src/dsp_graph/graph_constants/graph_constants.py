"""Identifiers, limits and messages of the graph topology."""

from src.dsp_core import DspLog, NodeIds


class GraphConstants:
    """Topology identifiers, limits, and diagnostic strings."""

    INPUT_NODE_ID: str = NodeIds.INPUT
    OUTPUT_NODE_ID: str = NodeIds.OUTPUT
    MAX_NODES: int = 64
    MAX_EDGES: int = 128
    LOG_SLOT: int = DspLog.s_RegisterComponent("audio_graph")  # real-time failure events
    MSG_NODE_REGISTERED: str = "Node registered in audio graph"
    MSG_NODE_REMOVED: str = "Node removed from audio graph"
    MSG_NODE_EXISTS: str = "Node ID already exists in audio graph"
    MSG_NODE_NOT_FOUND: str = "Node ID not found in audio graph"
    MSG_MAX_NODES: str = "Maximum graph node capacity reached"
    MSG_MAX_EDGES: str = "Maximum graph edge capacity reached"
    MSG_SELF_LOOP: str = "Self-loop edge is forbidden in DAG"
    MSG_INPUT_TAKEN: str = "Each input takes one wire; a second one goes into"
    MSG_NODE_WITHOUT_INPUT: str = "This node feeds the voice chain but gets no sound itself"
    MSG_CYCLE_DETECTED: str = "The wires would make a loop"
    MSG_PLAN_COMPILED: str = "Audio DAG compiled cleanly"
    MSG_RATE_REFUSED: str = "A node did not take the new sample rate"
    MSG_RATE_REFUSED_BY: str = "Without the new sample rate: {names}"
    PART_SOLO_CLONES: str = "solo clones"
    MSG_NO_FAULT_SUMMARY: str = "The failures of the nodes could not be summed up"
    MSG_WORKER_NOT_STARTED: str = "The background worker of a node did not start"
    MSG_WORKER_NOT_STOPPED: str = "The background worker of a node did not stop"
    MSG_WORKERS_FAILED: str = "The background workers could not be started or stopped"
    MSG_VOICE_MODELS_LOADED: str = "Detector model loaded"
    MSG_VOICE_MODELS_UNUSED: str = (
        "Model downloaded; no speech gate uses it yet (choose it as Detector Backend)"
    )
    MSG_VOICE_MODELS_FALLBACK: str = (
        "The model file is installed, but the speech gate still runs a fallback detector "
        "(is onnxruntime installed?)"
    )

