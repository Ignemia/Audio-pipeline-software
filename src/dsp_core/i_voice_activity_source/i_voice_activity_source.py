"""Capability: nodes that publish speech/no-speech decisions to external hooks."""

from abc import ABC, abstractmethod
from typing import Any

from src.dsp_core.enums import VoiceActivityReason
from src.dsp_core.vad_status import VadStatus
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
    def m_release_vad(self, reason: VoiceActivityReason) -> bool:
        """DSP thread: the node stops being processed; publish active:false now.

        The node also drops its decision and the audio it still holds, so it comes back closed
        and empty and neither presses again nor replays (KD-036).
        """
        ...

    @abstractmethod
    def m_prepare_vad_model(self, backend: str) -> Any:
        """Off the DSP thread: load a detector for backend; None when the node does not use it."""
        ...

    @abstractmethod
    def m_reload_vad_model(self, prepared: Any) -> bool:
        """DSP thread: install the prepared detector (never builds); True when it runs."""
        ...

    @abstractmethod
    def m_get_vad_status(self) -> VadStatus:
        """Return the latest decision with the state of the model."""
        ...
