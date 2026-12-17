"""Canonical keys of IVoiceActivitySource.m_get_vad_status and the hook/health payloads."""


class VadStatusKeys:
    """One home for the status dictionary keys shared by node, health block and hook status."""

    NODE_ID: str = "node_id"
    ACTIVE: str = "active"
    PROBABILITY: str = "probability"
    STATE: str = "state"
    BACKEND: str = "backend"
    MODEL_LOADED: str = "model_loaded"
    VAD_FAULT: str = "vad_fault"
    CLIENTS: str = "clients"
    HEALTH_NODE_KEYS: tuple[str, ...] = (NODE_ID, BACKEND, MODEL_LOADED, VAD_FAULT)
