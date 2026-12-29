"""Identifiers, limits and messages of the graph topology."""

from src.dsp_core import DspLog, NodeIds


class GraphConstants:
    """Topology identifiers, limits, and diagnostic strings."""

    INPUT_NODE_ID: str = NodeIds.INPUT
    OUTPUT_NODE_ID: str = NodeIds.OUTPUT
    MAX_NODES: int = 64
    MAX_EDGES: int = 128
    # the only nodes with a second input for a noise reference (InputPortRole.ANC_REF)
    REFERENCE_INPUT_NODE_IDS: frozenset[str] = frozenset({NodeIds.ANC_FILTER})
    WIRING_FADE_MS: float = 5.0  # from the old chain to the new one, as Solo fades
    LOG_SLOT: int = DspLog.s_RegisterComponent("audio_graph")  # real-time failure events
    MSG_NODE_REGISTERED: str = "Node registered in audio graph"
    MSG_NODE_EXISTS: str = "Node ID already exists in audio graph"
    MSG_NODE_NOT_FOUND: str = "Node ID not found in audio graph"
    MSG_MAX_NODES: str = "Maximum graph node capacity reached"
    MSG_MAX_EDGES: str = "Maximum graph edge capacity reached"
    MSG_SELF_LOOP: str = "Self-loop edge is forbidden in DAG"
    MSG_INPUT_TAKEN: str = "Each input takes one wire; a second one goes into"
    MSG_NO_REFERENCE_INPUT: str = "There is no noise reference input on"
    MSG_NODE_WITHOUT_INPUT: str = "This node feeds the voice chain but gets no sound itself"
    MSG_CYCLE_DETECTED: str = "The wires would make a loop"
    MSG_PLAN_COMPILED: str = "Audio DAG compiled cleanly"
    MSG_INVALID_SAMPLE_RATE: str = "Invalid sample rate: {rate}"
    MSG_RATE_UPDATED: str = "Pipeline sample rate updated"
    MSG_RATE_REFUSED: str = "A node did not take the new sample rate"
    MSG_RATE_REFUSED_BY: str = "Without the new sample rate: {names}"
    PART_SOLO_CLONES: str = "solo clones"
    PART_WIRING_FADE: str = "fade of a changed wiring"
    MSG_PREVIEW_NOT_PREPARED: str = "A node copy for the preview could not be prepared"
    MSG_PREVIEW_COPY_REFUSED: str = "The node copy for the preview refused the new settings"
    MSG_NO_FAULT_SUMMARY: str = "The failures of the nodes could not be summed up"
    MSG_WORKER_NOT_STARTED: str = "The background worker of a node did not start"
    MSG_WORKER_NOT_STOPPED: str = "The background worker of a node did not stop"
    MSG_WORKERS_FAILED: str = "The background workers could not be started or stopped"
