"""Immutable speech/no-speech decision published by a voice activity source."""

from src.dsp_core.display_decimals_constants import DisplayDecimalsConstants
from src.dsp_core.enums import VoiceActivityReason, VoiceActivityState
from src.dsp_core.vad_status_keys import VadStatusKeys


class VoiceActivityEvent:
    """One gate decision (edge or snapshot) with the context external hooks need."""

    __slots__ = (
        "m_active",
        "m_probability",
        "m_seq",
        "m_state",
        "m_reason",
        "m_backend",
        "m_timestamp_ns",
        "m_node_id",
        "m_speaker_id",
    )

    def __init__(
        self,
        active: bool,
        probability: float,
        seq: int,
        state: VoiceActivityState = VoiceActivityState.SILENT,
        reason: VoiceActivityReason = VoiceActivityReason.DECISION,
        backend: str = "",
        timestamp_ns: int = 0,
        node_id: str = "",
        speaker_id: str | None = None,
    ) -> None:
        """Store the decision fields; speaker_id stays None until NN-2 (Task 13-004)."""
        try:
            self.m_active: bool = active
            self.m_probability: float = float(probability)
            self.m_seq: int = seq
            self.m_state: VoiceActivityState = state
            self.m_reason: VoiceActivityReason = reason
            self.m_backend: str = backend
            self.m_timestamp_ns: int = timestamp_ns
            self.m_node_id: str = node_id
            self.m_speaker_id: str | None = speaker_id
        except Exception as exc:
            raise ValueError(f"Invalid VoiceActivityEvent: {exc}") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize to the JSON-safe hook payload."""
        try:
            return {
                VadStatusKeys.ACTIVE: self.m_active,
                VadStatusKeys.PROBABILITY: round(
                    self.m_probability, DisplayDecimalsConstants.PROBABILITY_DECIMALS
                ),
                VadStatusKeys.SEQ: self.m_seq,
                VadStatusKeys.STATE: self.m_state.value,
                VadStatusKeys.REASON: self.m_reason.value,
                VadStatusKeys.BACKEND: self.m_backend,
                VadStatusKeys.TIMESTAMP_NS: self.m_timestamp_ns,
                VadStatusKeys.NODE_ID: self.m_node_id,
                VadStatusKeys.SPEAKER_ID: self.m_speaker_id,
            }
        except Exception:
            return {}
        finally:
            pass
