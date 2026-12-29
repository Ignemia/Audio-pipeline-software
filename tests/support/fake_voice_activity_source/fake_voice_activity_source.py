"""Scriptable IVoiceActivitySource used by the VAD hook broadcaster tests."""

from src.dsp_core import (
    IVoiceActivitySource,
    VadStatus,
    VoiceActivityEvent,
    VoiceActivityReason,
    VoiceActivityState,
)


class FakeVoiceActivitySource(IVoiceActivitySource):
    """Queues edges pushed by the test and reports them to the broadcaster."""

    def __init__(self, node_id: str = "speech_gate") -> None:
        """Start inactive with an empty edge queue."""
        try:
            self.m_node_id: str = node_id
            self.m_pending: list[VoiceActivityEvent] = []
            self.m_seq: int = 0
            self.m_active: bool = False
            self.m_fault: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_push_edge(self, active: bool) -> VoiceActivityEvent:
        """Queue one decision edge as the node's publisher would."""
        try:
            self.m_seq += 1
            self.m_active = active
            event = self.m_make(VoiceActivityReason.DECISION)
            self.m_pending.append(event)
            return event
        except Exception:
            raise
        finally:
            pass

    def m_make(self, reason: VoiceActivityReason) -> VoiceActivityEvent:
        """Build an event for the current state."""
        try:
            return VoiceActivityEvent(
                active=self.m_active,
                probability=0.9 if self.m_active else 0.0,
                seq=self.m_seq,
                state=VoiceActivityState.ACTIVE if self.m_active else VoiceActivityState.SILENT,
                reason=reason,
                backend="fake",
                timestamp_ns=1,
                node_id=self.m_node_id,
            )
        except Exception:
            raise
        finally:
            pass

    def m_get_vad_snapshot(self) -> VoiceActivityEvent:
        """Return the current state."""
        try:
            return self.m_make(VoiceActivityReason.DECISION)
        except Exception:
            raise
        finally:
            pass

    def m_consume_vad_events(self, out: list[VoiceActivityEvent], max_n: int) -> int:
        """Move queued edges into out."""
        try:
            take = self.m_pending[:max_n]
            del self.m_pending[:max_n]
            out.extend(take)
            return len(take)
        except Exception:
            raise
        finally:
            pass

    def m_is_vad_broadcast_enabled(self) -> bool:
        """Always broadcasting."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def m_release_vad(self, reason: VoiceActivityReason) -> bool:
        """Queue a release edge like the node's publisher."""
        try:
            if self.m_active:
                self.m_push_edge(False)
                self.m_pending[-1].m_reason = reason
            return True
        except Exception:
            raise
        finally:
            pass

    def m_prepare_vad_model(self, backend: str) -> object:
        """Hand back a token naming the backend."""
        try:
            return backend
        except Exception:
            raise
        finally:
            pass

    def m_reload_vad_model(self, prepared: object) -> bool:
        """Accept any prepared backend."""
        try:
            return prepared is not None
        except Exception:
            raise
        finally:
            pass

    def m_get_vad_status(self) -> VadStatus:
        """Return the documented status, taken from the snapshot like the real node's."""
        try:
            event = self.m_get_vad_snapshot()
            return VadStatus(
                node_id=event.m_node_id,
                active=event.m_active,
                probability=event.m_probability,
                state=event.m_state.value,
                backend=event.m_backend,
                model_loaded=True,
                vad_fault=self.m_fault,
            )
        except Exception:
            raise
        finally:
            pass
