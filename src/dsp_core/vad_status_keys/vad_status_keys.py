"""Canonical keys of IVoiceActivitySource.m_get_vad_status and the hook/health payloads."""


class VadStatusKeys:
    """One home for the status dictionary keys the node answers and the host reads."""

    NODE_ID: str = "node_id"
    ACTIVE: str = "active"
    PROBABILITY: str = "probability"
    STATE: str = "state"
    BACKEND: str = "backend"
    MODEL_LOADED: str = "model_loaded"
    VAD_FAULT: str = "vad_fault"
    SEQ: str = "seq"
    REASON: str = "reason"
    TIMESTAMP_NS: str = "timestamp_ns"
    SPEAKER_ID: str = "speaker_id"
