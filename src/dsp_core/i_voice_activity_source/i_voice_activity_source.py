"""Capability: nodes that publish speech/no-speech decisions to external hooks."""

from abc import ABC, abstractmethod

from src.dsp_core.voice_activity_event import VoiceActivityEvent


class IVoiceActivitySource(ABC):
    """A node whose decisions are broadcast (push hook, virtual push-to-talk)."""

    @abstractmethod
    def m_get_vad_snapshot(self) -> VoiceActivityEvent:
        """Return the latest decision (status polling)."""
        ...

    @abstractmethod
    def m_consume_vad_events(self, out: list[VoiceActivityEvent], max_n: int) -> int:
        """Move up to max_n pending edge events into out; returns the count (broadcaster)."""
        ...

    @abstractmethod
    def m_is_vad_broadcast_enabled(self) -> bool:
        """Return False for audition shadow clones, which must never drive external hooks."""
        ...

    @abstractmethod
    def m_reload_vad_model(self) -> bool:
        """Rebuild the detector runner (a freshly downloaded model is picked up without restart)."""
        ...

    @abstractmethod
    def m_get_vad_status(self) -> dict[str, object]:
        """Return node_id, active, probability, state, backend, model_loaded and vad_fault."""
        ...
