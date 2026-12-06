"""Audition constants."""


class AuditionConstants:
    """Crossfade window duration, display labels, and JSON keys."""

    CROSSFADE_MS: float = 5.0
    MIN_CROSSFADE_SAMPLES: int = 16
    LABEL_MASTER: str = "Master Output"
    LABEL_INPUT_NODE: str = "Mic Input"
    LABEL_RAW_MIC: str = "Mic Input"
    LABEL_RAW_BYPASS: str = "Raw Bypass (No Nodes)"
    KEY_MODE: str = "mode"
    KEY_SELECTED_IDS: str = "selected_node_ids"
    KEY_LABEL: str = "label"
    MIN_MULTI_NODES: int = 2
    MSG_AUDITION_UPDATED: str = "Audition selection updated"
    MSG_INVALID_AUDITION_MODE: str = (
        "Invalid audition mode; expected one of: output, input, solo, multi"
    )

