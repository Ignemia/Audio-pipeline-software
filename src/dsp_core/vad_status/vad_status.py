"""State of one voice activity source for the status and health answers."""

from src.dsp_core.vad_status_keys import VadStatusKeys


class VadStatus:
    """The latest decision of a source together with the state of its model."""

    __slots__ = (
        "m_node_id",
        "m_active",
        "m_probability",
        "m_state",
        "m_backend",
        "m_model_loaded",
        "m_vad_fault",
    )

    def __init__(
        self,
        node_id: str = "",
        active: bool = False,
        probability: float = 0.0,
        state: str = "",
        backend: str = "",
        model_loaded: bool = False,
        vad_fault: bool = False,
    ) -> None:
        """Store the fields; the defaults describe a source that could not be read."""
        try:
            self.m_node_id: str = node_id
            self.m_active: bool = active
            self.m_probability: float = probability
            self.m_state: str = state
            self.m_backend: str = backend
            self.m_model_loaded: bool = model_loaded
            self.m_vad_fault: bool = vad_fault
        except Exception as exc:
            raise ValueError(f"Invalid VadStatus: {exc}") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize to the JSON-safe status entry."""
        try:
            return {
                VadStatusKeys.NODE_ID: self.m_node_id,
                VadStatusKeys.ACTIVE: self.m_active,
                VadStatusKeys.PROBABILITY: self.m_probability,
                VadStatusKeys.STATE: self.m_state,
                VadStatusKeys.BACKEND: self.m_backend,
                VadStatusKeys.MODEL_LOADED: self.m_model_loaded,
                VadStatusKeys.VAD_FAULT: self.m_vad_fault,
            }
        except Exception:
            return {}
        finally:
            pass
