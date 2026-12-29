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
    MSG_AUDITION_UPDATED: str = "What you hear was changed"
    MSG_AUDITION_FAILED: str = "What you hear could not be changed"
    MSG_AUDITION_MODE_MISMATCH: str = "This way of listening does not fit the chosen filters"
    MSG_AUDITION_NOT_READY: str = (
        "The filter could not be prepared for listening, so you still hear what you heard before"
    )
    MSG_INVALID_AUDITION_MODE: str = "This way of listening is unknown; the app knows " + ", ".join(
        mode.value for mode in AuditionMode
    )

