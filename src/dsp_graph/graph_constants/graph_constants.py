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
    MSG_NODE_EXISTS: str = "There is already a filter with this id"
    MSG_NODE_NOT_FOUND: str = "The app does not know this filter"
    MSG_MAX_NODES: str = "There is no room for another filter"
    MSG_MAX_EDGES: str = "There are too many wires"
    MSG_SELF_LOOP: str = "A filter cannot be wired to itself"
    MSG_INPUT_TAKEN: str = "Each input takes only one wire, and this filter would get two"
    MSG_NO_REFERENCE_INPUT: str = "This filter has no input for a noise reference"
    MSG_NODE_WITHOUT_INPUT: str = "This filter feeds the voice but gets no sound itself"
    MSG_CYCLE_DETECTED: str = "The wires would make a loop"
    MSG_WIRING_FAILED: str = "The wiring could not be changed"
    MSG_NODE_FAILED: str = "The filter could not be reached"
    MSG_PLAN_COMPILED: str = "The wiring is in use"
    MSG_INVALID_SAMPLE_RATE: str = "Invalid sample rate: {rate}"
    MSG_RATE_UPDATED: str = "All filters work with the new sample rate"
    MSG_RATE_REFUSED: str = "A filter did not take the new sample rate"
    MSG_RATE_REFUSED_BY: str = "Without the new sample rate: {names}"
    PART_SOLO_CLONES: str = "solo clones"
    PART_WIRING_FADE: str = "fade of a changed wiring"
    MSG_PREVIEW_NOT_PREPARED: str = "A copy of the filter for the preview could not be prepared"
    MSG_PREVIEW_COPY_REFUSED: str = "The preview copy of the filter refused the new settings"
    MSG_DETECTOR_FAILED: str = "The speech detector could not be changed"
    MSG_NO_FAULT_SUMMARY: str = "The failures of the nodes could not be summed up"
    MSG_WORKER_NOT_STARTED: str = "The background worker of a node did not start"
    MSG_WORKER_NOT_STOPPED: str = "The background worker of a node did not stop"
    MSG_WORKERS_FAILED: str = "The background workers could not be started or stopped"
