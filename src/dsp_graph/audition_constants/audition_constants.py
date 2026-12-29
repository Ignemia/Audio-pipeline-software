"""Crossfade time, labels and JSON keys of click-to-audition."""

from src.dsp_core import AudioNodeConstants
from src.dsp_graph.enums import AuditionMode


class AuditionConstants:
    """Crossfade window duration, display labels, and JSON keys."""

    CROSSFADE_MS: float = 5.0
    LABEL_MASTER: str = "Master Output"
    LABEL_INPUT_NODE: str = AudioNodeConstants.INPUT_NODE_NAME
    LABEL_RAW_BYPASS: str = "Microphone without filters"
    LABEL_SOLO: str = "Solo ({input_id} -> {node_id})"
    LABEL_CHAIN: str = "Chain ({node_ids})"
    CHAIN_SEPARATOR: str = " -> "
    KEY_MODE: str = "mode"
    KEY_SELECTED_IDS: str = "selected_node_ids"
    KEY_LABEL: str = "label"
    MSG_AUDITION_UPDATED: str = "Audition selection updated"
    MSG_AUDITION_MODE_MISMATCH: str = "The audition mode does not fit the selected nodes"
    MSG_AUDITION_NOT_READY: str = (
        "The preview could not be prepared; the monitor still plays the previous selection"
    )
    MSG_INVALID_AUDITION_MODE: str = "Invalid audition mode; expected one of: " + ", ".join(
        mode.value for mode in AuditionMode
    )

